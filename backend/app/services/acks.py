"""Idempotent alert acknowledgement service (G5, ADR-009)."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Acknowledgement, Alert, AlertStatus, User, UserRole
from app.services import audit
from app.services.alerts import is_alert_visible_to_user

_ALLOWED_ACK_ROLES = {UserRole.STUDENT, UserRole.STAFF}


def acknowledge(db: Session, user: User, alert_id: int) -> tuple[Acknowledgement, bool]:
    """Acknowledge an active, visible alert idempotently; audit first call only."""

    if user.role not in _ALLOWED_ACK_ROLES:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    alert = db.get(Alert, alert_id)
    if alert is None or not is_alert_visible_to_user(alert, user):
        raise HTTPException(status_code=404, detail="Alert not found.")

    if alert.status is not AlertStatus.ACTIVE:
        raise HTTPException(
            status_code=409,
            detail="Resolved alerts cannot be acknowledged.",
        )

    existing = db.scalar(
        select(Acknowledgement).where(
            Acknowledgement.alert_id == alert.id,
            Acknowledgement.user_id == user.id,
        )
    )
    if existing is not None:
        return existing, False

    ack = Acknowledgement(alert_id=alert.id, user_id=user.id)
    try:
        with db.begin_nested():
            db.add(ack)
            db.flush()
    except IntegrityError:
        existing_after_race = db.scalar(
            select(Acknowledgement).where(
                Acknowledgement.alert_id == alert.id,
                Acknowledgement.user_id == user.id,
            )
        )
        if existing_after_race is not None:
            return existing_after_race, False
        raise

    audit.record(
        db,
        action="alert.acknowledge",
        actor_id=user.id,
        entity="alert",
        entity_id=alert.id,
        meta={"acknowledgement_id": ack.id},
    )
    db.commit()
    db.refresh(ack)
    return ack, True
