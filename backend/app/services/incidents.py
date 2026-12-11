"""Incident intake and queue service (P2).

Structural human-gate rule (G1): this module never imports alerts, notifications, or
acknowledgements. Incidents always start as pending and can only leave pending through
an operator decision in P3.
"""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Incident, IncidentStatus, User, UserRole, Zone
from app.rbac import scope_zone
from app.schemas import IncidentCreate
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
    db: Session, status: IncidentStatus | None = IncidentStatus.PENDING
) -> list[Incident]:
    """Return incidents for the operator verification queue."""

    statement = (
        select(Incident)
        .options(joinedload(Incident.zone), joinedload(Incident.reporter))
        .order_by(Incident.created_at.desc(), Incident.id.desc())
    )
    if status is not None:
        statement = statement.where(Incident.status == status)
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
