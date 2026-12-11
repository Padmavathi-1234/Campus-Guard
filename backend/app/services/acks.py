"""Idempotent alert acknowledgement service (G5, ADR-009)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import case, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Acknowledgement,
    Alert,
    AlertStatus,
    AssistanceRequest,
    AssistanceRequestStatus,
    User,
    UserRole,
)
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


def request_assistance(
    db: Session, user: User, alert_id: int, note: str = ""
) -> AssistanceRequest:
    """Create an open assistance request on an active, visible alert (P6 #48 / AC-STR-1)."""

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
            detail="Assistance can only be requested on an active alert.",
        )

    existing_open = db.scalar(
        select(AssistanceRequest).where(
            AssistanceRequest.alert_id == alert.id,
            AssistanceRequest.user_id == user.id,
            AssistanceRequest.status == AssistanceRequestStatus.OPEN,
        )
    )
    if existing_open is not None:
        raise HTTPException(
            status_code=409,
            detail="You already have an open assistance request for this alert.",
        )

    req = AssistanceRequest(
        alert_id=alert.id,
        user_id=user.id,
        note=note,
        status=AssistanceRequestStatus.OPEN,
    )
    try:
        with db.begin_nested():
            db.add(req)
            db.flush()
    except IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail="You already have an open assistance request for this alert.",
        ) from exc

    audit.record(
        db,
        action="alert.assist_request",
        actor_id=user.id,
        entity="alert",
        entity_id=alert.id,
        meta={"assistance_request_id": req.id},
    )
    db.commit()

    loaded = db.scalar(
        select(AssistanceRequest)
        .options(joinedload(AssistanceRequest.user))
        .where(AssistanceRequest.id == req.id)
    )
    return loaded if loaded is not None else req


def list_assistance_requests(
    db: Session, operator: User, alert_id: int
) -> list[AssistanceRequest]:
    """List assistance requests for an alert (operator only, open first)."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")

    open_first = case(
        (AssistanceRequest.status == AssistanceRequestStatus.OPEN, 0),
        else_=1,
    )
    statement = (
        select(AssistanceRequest)
        .options(joinedload(AssistanceRequest.user))
        .where(AssistanceRequest.alert_id == alert.id)
        .order_by(open_first, AssistanceRequest.created_at.desc(), AssistanceRequest.id.desc())
    )
    return list(db.scalars(statement))


def handle_assistance_request(
    db: Session, operator: User, request_id: int
) -> AssistanceRequest:
    """Mark an open assistance request as handled and record an audit row."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    req = db.scalar(
        select(AssistanceRequest)
        .options(joinedload(AssistanceRequest.user))
        .where(AssistanceRequest.id == request_id)
    )
    if req is None:
        raise HTTPException(status_code=404, detail="Assistance request not found.")

    if req.status is not AssistanceRequestStatus.OPEN:
        raise HTTPException(
            status_code=409,
            detail="Assistance request has already been handled.",
        )

    req.status = AssistanceRequestStatus.HANDLED
    req.handled_at = datetime.now(UTC)
    req.handled_by = operator.id
    db.flush()

    audit.record(
        db,
        action="alert.assist_handle",
        actor_id=operator.id,
        entity="assistance_request",
        entity_id=req.id,
        meta={"alert_id": req.alert_id},
    )
    db.commit()
    db.refresh(req)
    return req
