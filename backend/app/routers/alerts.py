"""Alerts router: creation, scoped active listing, and acknowledgements (G2, G4, G5)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Alert, User, UserRole
from app.rbac import current_user, require_roles
from app.schemas import AcknowledgementSummary, ActiveAlertSummary, AlertCreate, AlertSummary
from app.services import acks as acks_service
from app.services import alerts as alerts_service

router = APIRouter(prefix="/alerts", tags=["alerts"])

_OPERATOR_ONLY = require_roles(UserRole.OPERATOR)
_ACK_ROLES = require_roles(UserRole.STUDENT, UserRole.STAFF)


def _to_summary(alert: Alert) -> AlertSummary:
    return AlertSummary(
        id=alert.id,
        incident_id=alert.incident_id,
        type=alert.type,
        severity=alert.severity,
        instructions=alert.instructions,
        zone_id=alert.zone_id,
        zone_name=alert.zone.name if alert.zone is not None else None,
        status=alert.status,
        created_by=alert.created_by,
        created_at=alert.created_at,
        updated_at=alert.updated_at,
    )


@router.post("", response_model=AlertSummary, status_code=201)
def create_alert(
    body: AlertCreate,
    request: Request,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> AlertSummary:
    alert = alerts_service.create_alert(
        db,
        operator,
        body,
        settings=request.app.state.settings,
    )
    return _to_summary(alert)


@router.get("/active", response_model=list[ActiveAlertSummary])
def list_active_alerts(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> list[ActiveAlertSummary]:
    alerts = alerts_service.list_active_alerts(db, user)
    ack_map = alerts_service.get_user_acknowledgements(
        db, user, [alert.id for alert in alerts]
    )
    results: list[ActiveAlertSummary] = []
    for alert in alerts:
        ack = ack_map.get(alert.id)
        results.append(
            ActiveAlertSummary(
                **_to_summary(alert).model_dump(),
                acknowledged=ack is not None,
                acknowledged_at=ack.created_at if ack is not None else None,
            )
        )
    return results


@router.post("/{alert_id}/acknowledge", response_model=AcknowledgementSummary)
def acknowledge_alert(
    alert_id: int,
    user: User = Depends(_ACK_ROLES),
    db: Session = Depends(get_db),
) -> AcknowledgementSummary:
    ack, _ = acks_service.acknowledge(db, user, alert_id)
    return AcknowledgementSummary.model_validate(ack)
