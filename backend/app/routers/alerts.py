"""Alerts router: creation, scoped active listing, and acknowledgements (G2, G4, G5)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Alert, AlertStatus, User, UserRole
from app.rbac import current_user, require_roles
from app.schemas import (
    AcknowledgementSummary,
    ActiveAlertSummary,
    AlertCreate,
    AlertResponseSummary,
    AlertStatusUpdate,
    AlertSummary,
    AlertUpdateCreate,
    AlertUpdateSummary,
    AssistanceRequestCreate,
    AssistanceRequestSummary,
)
from app.services import acks as acks_service
from app.services import alerts as alerts_service
from app.services import responses as responses_service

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
    zone_id: int | None = Query(default=None, gt=0),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> list[ActiveAlertSummary]:
    alerts = alerts_service.list_active_alerts(db, user, zone_id=zone_id)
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


@router.get("", response_model=list[AlertSummary])
def list_alerts(
    status: AlertStatus | None = Query(default=None),
    zone_id: int | None = Query(default=None, gt=0),
    _: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> list[AlertSummary]:
    return [
        _to_summary(alert)
        for alert in alerts_service.list_alerts_for_operator(
            db, status=status, zone_id=zone_id
        )
    ]


@router.post("/{alert_id}/updates", response_model=AlertUpdateSummary, status_code=201)
def post_alert_update(
    alert_id: int,
    body: AlertUpdateCreate,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> AlertUpdateSummary:
    update = alerts_service.add_update(db, operator, alert_id, body.message)
    return AlertUpdateSummary.model_validate(update)


@router.patch("/{alert_id}/status", response_model=AlertSummary)
def patch_alert_status(
    alert_id: int,
    body: AlertStatusUpdate,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> AlertSummary:
    alert = alerts_service.update_status(db, operator, alert_id, body.status)
    return _to_summary(alert)


@router.get("/{alert_id}/responses", response_model=AlertResponseSummary)
def get_alert_responses(
    alert_id: int,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> AlertResponseSummary:
    return responses_service.get_responses(db, operator, alert_id)


def _to_assist_summary(req) -> AssistanceRequestSummary:  # noqa: ANN001
    return AssistanceRequestSummary(
        id=req.id,
        alert_id=req.alert_id,
        user_id=req.user_id,
        user_name=req.user.name if req.user is not None else None,
        note=req.note,
        status=req.status,
        created_at=req.created_at,
        handled_at=req.handled_at,
    )


@router.post("/{alert_id}/assist", response_model=AssistanceRequestSummary, status_code=201)
def request_assistance(
    alert_id: int,
    body: AssistanceRequestCreate,
    user: User = Depends(_ACK_ROLES),
    db: Session = Depends(get_db),
) -> AssistanceRequestSummary:
    req = acks_service.request_assistance(db, user, alert_id, note=body.note)
    return _to_assist_summary(req)


@router.get("/{alert_id}/assist", response_model=list[AssistanceRequestSummary])
def list_alert_assistance(
    alert_id: int,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> list[AssistanceRequestSummary]:
    return [
        _to_assist_summary(req)
        for req in acks_service.list_assistance_requests(db, operator, alert_id)
    ]


@router.patch("/assist/{request_id}", response_model=AssistanceRequestSummary)
def handle_assistance(
    request_id: int,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> AssistanceRequestSummary:
    req = acks_service.handle_assistance_request(db, operator, request_id)
    return _to_assist_summary(req)
