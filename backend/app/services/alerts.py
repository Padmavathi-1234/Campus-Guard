"""Alert creation service enforcing the human gate and scope rules (G2, G4, G6)."""

from __future__ import annotations

import logging

from fastapi import HTTPException
from sqlalchemy import case, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.config import Settings
from app.models import (
    Acknowledgement,
    Alert,
    AlertStatus,
    AlertUpdate,
    Delivery,
    DeliveryStatus,
    Incident,
    IncidentStatus,
    Severity,
    User,
    UserRole,
    Zone,
)
from app.schemas import AlertCreate
from app.services import audit
from app.services.notifications import (
    InAppNotifier,
    NotificationPort,
    enqueue_deliveries,
    resolve_recipients,
)

logger = logging.getLogger(__name__)

_SEVERITY_ORDER = case(
    (Alert.severity == Severity.CRITICAL, 0),
    (Alert.severity == Severity.HIGH, 1),
    (Alert.severity == Severity.MEDIUM, 2),
    else_=3,
)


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


def is_alert_visible_to_user(alert: Alert, user: User) -> bool:
    """Return True if ``user`` is allowed to see ``alert`` under zone scope rules (G4)."""

    if user.role is UserRole.OPERATOR:
        return True
    if alert.zone_id is None:
        return True
    return user.zone_id is not None and alert.zone_id == user.zone_id


def list_active_alerts(db: Session, user: User) -> list[Alert]:
    """List active alerts in ``user``'s scope sorted by severity then newest (G4)."""

    statement = (
        select(Alert)
        .options(joinedload(Alert.zone))
        .where(Alert.status == AlertStatus.ACTIVE)
    )
    if user.role is not UserRole.OPERATOR:
        if user.zone_id is None:
            statement = statement.where(Alert.zone_id.is_(None))
        else:
            statement = statement.where(
                or_(Alert.zone_id == user.zone_id, Alert.zone_id.is_(None))
            )

    statement = statement.order_by(_SEVERITY_ORDER, Alert.created_at.desc(), Alert.id.desc())
    return list(db.scalars(statement))


def get_user_acknowledgements(
    db: Session, user: User, alert_ids: list[int]
) -> dict[int, Acknowledgement]:
    """Return ``user``'s own acknowledgements keyed by alert id."""

    if not alert_ids:
        return {}
    rows = db.scalars(
        select(Acknowledgement).where(
            Acknowledgement.user_id == user.id,
            Acknowledgement.alert_id.in_(alert_ids),
        )
    )
    return {ack.alert_id: ack for ack in rows}


def list_alerts_for_operator(
    db: Session,
    *,
    status: AlertStatus | None = None,
) -> list[Alert]:
    """List alerts for operators, optionally filtered by status."""

    statement = select(Alert).options(joinedload(Alert.zone))
    if status is not None:
        statement = statement.where(Alert.status == status)
    statement = statement.order_by(_SEVERITY_ORDER, Alert.created_at.desc(), Alert.id.desc())
    return list(db.scalars(statement))


def add_update(db: Session, operator: User, alert_id: int, message: str) -> AlertUpdate:
    """Append an operator status update to an alert and record an audit row (G6)."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")

    update = AlertUpdate(
        alert_id=alert.id,
        message=message,
        created_by=operator.id,
    )
    db.add(update)
    db.flush()

    audit.record(
        db,
        action="alert.update",
        actor_id=operator.id,
        entity="alert",
        entity_id=alert.id,
        meta={"update_id": update.id},
    )
    db.commit()
    db.refresh(update)
    return update


def update_status(
    db: Session, operator: User, alert_id: int, status: AlertStatus
) -> Alert:
    """Update alert status (active/resolved), cancelling pending deliveries on resolve."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")

    previous_status = alert.status
    alert.status = status
    db.flush()

    audit.record(
        db,
        action="alert.status_change",
        actor_id=operator.id,
        entity="alert",
        entity_id=alert.id,
        meta={"from": previous_status.value, "to": status.value},
    )

    if status is AlertStatus.RESOLVED:
        in_flight = list(
            db.scalars(
                select(Delivery).where(
                    Delivery.alert_id == alert.id,
                    Delivery.status.in_((DeliveryStatus.PENDING, DeliveryStatus.FAILED)),
                )
            )
        )
        for delivery in in_flight:
            delivery.status = DeliveryStatus.CANCELLED
            delivery.next_attempt_at = None
        if in_flight:
            audit.record(
                db,
                action="delivery.cancelled_on_resolve",
                actor_id=operator.id,
                entity="alert",
                entity_id=alert.id,
                meta={"cancelled_count": len(in_flight)},
            )

    db.commit()
    loaded = db.scalar(
        select(Alert).options(joinedload(Alert.zone)).where(Alert.id == alert.id)
    )
    return loaded if loaded is not None else alert
