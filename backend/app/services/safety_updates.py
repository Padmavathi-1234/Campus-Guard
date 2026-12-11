"""Voluntary safety updates service (P6 #51 / AC-STR-4).

Safety updates are standalone operator advisories. This module intentionally never
imports incidents, alerts, notifications, or acknowledgements so it cannot trigger a
broadcast or change incident state.
"""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import SafetyUpdate, User, UserRole, Zone
from app.rbac import scope_zone
from app.schemas import SafetyUpdateCreate
from app.services import audit


def publish_safety_update(
    db: Session,
    operator: User,
    payload: SafetyUpdateCreate,
) -> SafetyUpdate:
    """Publish a zone-scoped or campus-wide safety update (operator only)."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    target_zone_id: int | None = None
    if not payload.campus_wide:
        zone = db.scalar(
            select(Zone).where(Zone.id == payload.zone_id, Zone.is_active.is_(True))
        )
        if zone is None:
            raise HTTPException(
                status_code=422,
                detail="Selected zone does not exist or is inactive.",
            )
        target_zone_id = zone.id

    update = SafetyUpdate(
        title=payload.title,
        body=payload.body,
        zone_id=target_zone_id,
        created_by=operator.id,
    )
    db.add(update)
    db.flush()

    audit.record(
        db,
        action="safety_update.publish",
        actor_id=operator.id,
        entity="safety_update",
        entity_id=update.id,
        meta={
            "zone_id": target_zone_id,
            "campus_wide": target_zone_id is None,
        },
    )
    db.commit()

    loaded = db.scalar(
        select(SafetyUpdate)
        .options(joinedload(SafetyUpdate.zone))
        .where(SafetyUpdate.id == update.id)
    )
    return loaded if loaded is not None else update


def list_safety_updates(
    db: Session,
    user: User,
    requested_zone_id: int | None = None,
) -> list[SafetyUpdate]:
    """List safety updates visible to the caller (own zone + campus-wide; operators see all)."""

    scoped_zone_id = scope_zone(user, requested_zone_id)
    statement = select(SafetyUpdate).options(joinedload(SafetyUpdate.zone))

    if user.role is UserRole.OPERATOR:
        if scoped_zone_id is not None:
            statement = statement.where(SafetyUpdate.zone_id == scoped_zone_id)
    elif scoped_zone_id is None:
        statement = statement.where(SafetyUpdate.zone_id.is_(None))
    else:
        statement = statement.where(
            or_(
                SafetyUpdate.zone_id == scoped_zone_id,
                SafetyUpdate.zone_id.is_(None),
            )
        )

    statement = statement.order_by(SafetyUpdate.created_at.desc(), SafetyUpdate.id.desc())
    return list(db.scalars(statement))
