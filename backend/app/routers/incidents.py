"""Incident intake and reporter list routes (P2 #18)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Incident, User, UserRole
from app.rbac import require_roles
from app.schemas import IncidentCreate, IncidentSummary
from app.services import incidents as incidents_service

router = APIRouter(prefix="/incidents", tags=["incidents"])

_REPORTER_ROLES = require_roles(UserRole.STUDENT, UserRole.STAFF, UserRole.OPERATOR)


def _to_summary(incident: Incident) -> IncidentSummary:
    return IncidentSummary(
        id=incident.id,
        type=incident.type,
        zone_id=incident.zone_id,
        zone_name=incident.zone.name if incident.zone is not None else None,
        location_detail=incident.location_detail,
        description=incident.description,
        suggested_severity=incident.suggested_severity,
        status=incident.status,
        duplicate_of_id=incident.duplicate_of_id,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
    )


@router.post("", response_model=IncidentSummary, status_code=201)
def submit_incident(
    body: IncidentCreate,
    user: User = Depends(_REPORTER_ROLES),
    db: Session = Depends(get_db),
) -> IncidentSummary:
    incident = incidents_service.submit_incident(db, user, body)
    return _to_summary(incident)


@router.get("/mine", response_model=list[IncidentSummary])
def list_my_incidents(
    user: User = Depends(_REPORTER_ROLES),
    db: Session = Depends(get_db),
) -> list[IncidentSummary]:
    return [_to_summary(item) for item in incidents_service.list_my_incidents(db, user)]
