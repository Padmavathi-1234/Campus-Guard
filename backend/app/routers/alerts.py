"""Alerts router.

``POST /alerts`` creates an active alert solely from an approved incident (P3, G2).
``GET /alerts/active`` keeps the P0/P1 401 placeholder until P4 implements active
alert listing with fan-out and zone scoping.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Alert, User, UserRole
from app.rbac import require_roles
from app.schemas import AlertCreate, AlertSummary
from app.services import alerts as alerts_service

router = APIRouter(prefix="/alerts", tags=["alerts"])

_OPERATOR_ONLY = require_roles(UserRole.OPERATOR)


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


@router.get("/active")
def list_active_alerts() -> list[dict]:
    raise HTTPException(status_code=401, detail="Authentication required.")
