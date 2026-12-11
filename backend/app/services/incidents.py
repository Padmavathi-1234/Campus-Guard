"""Incident intake and queue service (P2).

Structural human-gate rule (G1): this module never imports alerts, notifications, or
acknowledgements. Incidents always start as pending and can only leave pending through
an operator decision in P3.
"""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Decision,
    DecisionOutcome,
    Incident,
    IncidentStatus,
    User,
    UserRole,
    Zone,
)
from app.rbac import scope_zone
from app.schemas import DecisionCreate, DuplicateMarkCreate, IncidentCreate
from app.services import audit


def submit_incident(db: Session, user: User, payload: IncidentCreate) -> Incident:
    """Create a pending incident after enforcing zone scope and recording an audit row."""

    scoped_zone_id = scope_zone(user, payload.zone_id)
    zone = db.scalar(
        select(Zone).where(Zone.id == scoped_zone_id, Zone.is_active.is_(True))
    )
    if zone is None:
        raise HTTPException(status_code=404, detail="Zone not found.")

    incident = Incident(
        reporter_id=user.id,
        type=payload.type,
        zone_id=zone.id,
        location_detail=payload.location_detail,
        description=payload.description,
        suggested_severity=payload.suggested_severity,
        status=IncidentStatus.PENDING,
        duplicate_of_id=None,
    )
    db.add(incident)
    db.flush()

    audit.record(
        db,
        action="incident.submit",
        actor_id=user.id,
        entity="incident",
        entity_id=incident.id,
        meta={
            "type": incident.type.value,
            "zone_id": incident.zone_id,
            "suggested_severity": incident.suggested_severity.value,
        },
    )
    db.commit()

    loaded = db.scalar(
        select(Incident)
        .options(joinedload(Incident.zone))
        .where(Incident.id == incident.id)
    )
    return loaded if loaded is not None else incident


def list_my_incidents(db: Session, user: User) -> list[Incident]:
    """Return only the caller's reported incidents, newest first (G11)."""

    statement = (
        select(Incident)
        .options(joinedload(Incident.zone))
        .where(Incident.reporter_id == user.id)
        .order_by(Incident.created_at.desc(), Incident.id.desc())
    )
    return list(db.scalars(statement))


def list_queue_incidents(
    db: Session,
    status: IncidentStatus | None = IncidentStatus.PENDING,
    zone_id: int | None = None,
) -> list[Incident]:
    """Return incidents for the operator verification queue."""

    statement = (
        select(Incident)
        .options(joinedload(Incident.zone), joinedload(Incident.reporter))
        .order_by(Incident.created_at.desc(), Incident.id.desc())
    )
    if status is not None:
        statement = statement.where(Incident.status == status)
    if zone_id is not None:
        statement = statement.where(Incident.zone_id == zone_id)
    return list(db.scalars(statement))


def get_visible_incident(db: Session, user: User, incident_id: int) -> Incident:
    """Return an incident if the user owns it or is an operator, else 404 (G11)."""

    statement = (
        select(Incident)
        .options(joinedload(Incident.zone), joinedload(Incident.reporter))
        .where(Incident.id == incident_id)
    )
    incident = db.scalar(statement)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found.")
    if user.role is not UserRole.OPERATOR and incident.reporter_id != user.id:
        raise HTTPException(status_code=404, detail="Incident not found.")
    return incident


def record_decision(
    db: Session, operator: User, incident_id: int, payload: DecisionCreate
) -> tuple[Decision, Incident]:
    """Approve or reject a pending incident and record an audit row in one transaction."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found.")

    if incident.status is not IncidentStatus.PENDING:
        raise HTTPException(
            status_code=409,
            detail="Only pending incidents can be decided.",
        )

    decision_row = Decision(
        incident_id=incident.id,
        operator_id=operator.id,
        decision=payload.decision,
        note=payload.note,
    )
    incident.status = (
        IncidentStatus.APPROVED
        if payload.decision is DecisionOutcome.APPROVED
        else IncidentStatus.REJECTED
    )
    db.add(decision_row)

    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Only pending incidents can be decided.",
        ) from exc

    audit.record(
        db,
        action="incident.decision",
        actor_id=operator.id,
        entity="incident",
        entity_id=incident.id,
        meta={
            "decision": payload.decision.value,
            "decision_id": decision_row.id,
        },
    )
    db.commit()
    db.refresh(decision_row)
    db.refresh(incident)
    return decision_row, incident


def mark_duplicate(
    db: Session,
    operator: User,
    incident_id: int,
    payload: DuplicateMarkCreate,
) -> Incident:
    """Mark a pending incident as duplicate of an active/approved same-zone incident (AC-STR-2)."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found.")

    if incident.status is not IncidentStatus.PENDING:
        raise HTTPException(
            status_code=409,
            detail="Only pending incidents can be marked as duplicate.",
        )

    if payload.duplicate_of_id == incident.id:
        raise HTTPException(
            status_code=409,
            detail="An incident cannot be marked as a duplicate of itself.",
        )

    parent = db.get(Incident, payload.duplicate_of_id)
    if parent is None:
        raise HTTPException(status_code=404, detail="Parent incident not found.")

    if parent.zone_id != incident.zone_id:
        raise HTTPException(
            status_code=409,
            detail="Duplicate incident must belong to the same zone.",
        )

    if parent.status not in {IncidentStatus.PENDING, IncidentStatus.APPROVED}:
        raise HTTPException(
            status_code=409,
            detail="Target incident must be pending or approved.",
        )

    incident.status = IncidentStatus.DUPLICATE
    incident.duplicate_of_id = parent.id
    db.flush()

    audit.record(
        db,
        action="incident.duplicate",
        actor_id=operator.id,
        entity="incident",
        entity_id=incident.id,
        meta={
            "duplicate_of_id": parent.id,
            "note": payload.note,
        },
    )
    db.commit()

    loaded = db.scalar(
        select(Incident)
        .options(joinedload(Incident.zone), joinedload(Incident.reporter))
        .where(Incident.id == incident.id)
    )
    return loaded if loaded is not None else incident
