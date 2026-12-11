"""Incident intake, reporter list and operator verification queue routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Incident, IncidentStatus, User, UserRole
from app.rbac import current_user, require_roles
from app.schemas import (
    DecisionCreate,
    DecisionSummary,
    DuplicateMarkCreate,
    IncidentCreate,
    IncidentSummary,
    OperatorIncidentSummary,
)
from app.services import incidents as incidents_service

router = APIRouter(prefix="/incidents", tags=["incidents"])

_REPORTER_ROLES = require_roles(UserRole.STUDENT, UserRole.STAFF, UserRole.OPERATOR)
_OPERATOR_ONLY = require_roles(UserRole.OPERATOR)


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


def _to_operator_summary(incident: Incident) -> OperatorIncidentSummary:
    return OperatorIncidentSummary(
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
        reporter_id=incident.reporter_id,
        reporter_name=incident.reporter.name,
        reporter_role=incident.reporter.role,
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


@router.get("", response_model=list[OperatorIncidentSummary])
def list_queue(
    status: IncidentStatus | None = Query(default=IncidentStatus.PENDING),
    zone_id: int | None = Query(default=None, gt=0),
    _: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> list[OperatorIncidentSummary]:
    return [
        _to_operator_summary(item)
        for item in incidents_service.list_queue_incidents(
            db, status=status, zone_id=zone_id
        )
    ]


@router.get("/{incident_id}", response_model=OperatorIncidentSummary | IncidentSummary)
def read_incident(
    incident_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> OperatorIncidentSummary | IncidentSummary:
    incident = incidents_service.get_visible_incident(db, user, incident_id)
    if user.role is UserRole.OPERATOR:
        return _to_operator_summary(incident)
    return _to_summary(incident)


@router.post("/{incident_id}/decision", response_model=DecisionSummary)
def decide_incident(
    incident_id: int,
    body: DecisionCreate,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> DecisionSummary:
    decision_row, incident = incidents_service.record_decision(
        db, operator, incident_id, body
    )
    return DecisionSummary(
        id=decision_row.id,
        incident_id=decision_row.incident_id,
        operator_id=decision_row.operator_id,
        decision=decision_row.decision,
        note=decision_row.note,
        status=incident.status,
        created_at=decision_row.created_at,
    )


@router.post("/{incident_id}/duplicate", response_model=OperatorIncidentSummary)
def mark_incident_duplicate(
    incident_id: int,
    body: DuplicateMarkCreate,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> OperatorIncidentSummary:
    incident = incidents_service.mark_duplicate(db, operator, incident_id, body)
    return _to_operator_summary(incident)
