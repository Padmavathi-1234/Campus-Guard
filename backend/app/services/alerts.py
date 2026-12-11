"""Alert creation service enforcing the human gate and scope rules (G2, G4, G6)."""

from __future__ import annotations

import logging

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.config import Settings
from app.models import Alert, AlertStatus, Incident, IncidentStatus, User, UserRole, Zone
from app.schemas import AlertCreate
from app.services import audit
from app.services.notifications import (
    InAppNotifier,
    NotificationPort,
    enqueue_deliveries,
    resolve_recipients,
)

logger = logging.getLogger(__name__)


def create_alert(
    db: Session,
    operator: User,
    payload: AlertCreate,
    *,
    notifier: NotificationPort | None = None,
    settings: Settings | None = None,
) -> Alert:
    """Create an active alert from an approved incident and fan out deliveries."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    incident = db.get(Incident, payload.incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found.")

    if incident.status is not IncidentStatus.APPROVED:
        raise HTTPException(
            status_code=409,
            detail="Alerts can only be created from an approved incident.",
        )

    existing = db.scalar(select(Alert).where(Alert.incident_id == incident.id))
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail="An alert already exists for this incident.",
        )

    if payload.campus_wide:
        resolved_zone_id: int | None = None
    else:
        zone = db.scalar(
            select(Zone).where(Zone.id == payload.zone_id, Zone.is_active.is_(True))
        )
        if zone is None:
            raise HTTPException(
                status_code=422,
                detail="Selected zone is invalid or inactive.",
            )
        resolved_zone_id = zone.id

    alert = Alert(
        incident_id=incident.id,
        type=incident.type,
        severity=payload.severity,
        instructions=payload.instructions,
        zone_id=resolved_zone_id,
        status=AlertStatus.ACTIVE,
        created_by=operator.id,
    )
    db.add(alert)

    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An alert already exists for this incident.",
        ) from exc

    audit.record(
        db,
        action="alert.create",
        actor_id=operator.id,
        entity="alert",
        entity_id=alert.id,
        meta={
            "incident_id": incident.id,
            "type": alert.type.value,
            "severity": alert.severity.value,
            "zone_id": alert.zone_id,
            "campus_wide": alert.zone_id is None,
        },
    )

    try:
        recipients = resolve_recipients(db, alert)
        enqueue_deliveries(db, alert, recipients)
        db.commit()
    except Exception:
        db.rollback()
        raise

    active_notifier = notifier or InAppNotifier(db, settings=settings)
    try:
        active_notifier.send(alert, recipients)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception(
            "Notification dispatch failed after alert commit",
            extra={"alert_id": alert.id},
        )

    loaded = db.scalar(
        select(Alert).options(joinedload(Alert.zone)).where(Alert.id == alert.id)
    )
    return loaded if loaded is not None else alert
