"""Append-only audit writer.

There is deliberately no update or delete function in this module: audit rows are
written once and never changed. Callers commit the surrounding transaction; the entry
is flushed so it gets an id and any constraint error surfaces immediately.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditLog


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
