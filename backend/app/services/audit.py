"""Append-only audit writer.

There is deliberately no update or delete function in this module: audit rows are
written once and never changed. Callers commit the surrounding transaction; the entry
is flushed so it gets an id and any constraint error surfaces immediately.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, User


def record(
    db: Session,
    *,
    action: str,
    actor_id: int | None,
    entity: str,
    entity_id: str | int | None = None,
    meta: dict[str, Any] | None = None,
) -> AuditLog:
    """Add one audit row to the session and flush it."""

    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        entity=entity,
        entity_id=None if entity_id is None else str(entity_id),
        meta_json=meta or {},
    )
    db.add(entry)
    db.flush()
    return entry


def list_audit_logs(
    db: Session,
    *,
    entity: str | None = None,
    action: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[tuple[AuditLog, str | None]]:
    """Return newest-first audit rows with optional entity/action filters."""

    statement = (
        select(AuditLog, User.name)
        .outerjoin(User, AuditLog.actor_id == User.id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    )
    if entity is not None:
        statement = statement.where(AuditLog.entity == entity)
    if action is not None:
        statement = statement.where(AuditLog.action == action)
    statement = statement.offset(offset).limit(limit)
    return list(db.execute(statement).all())
