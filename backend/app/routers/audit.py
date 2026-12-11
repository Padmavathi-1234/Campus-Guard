"""Operator-only filterable audit log router (G6, G11)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User, UserRole
from app.rbac import require_roles
from app.schemas import AuditLogSummary
from app.services import audit as audit_service

router = APIRouter(prefix="/audit", tags=["audit"])

_OPERATOR_ONLY = require_roles(UserRole.OPERATOR)


@router.get("", response_model=list[AuditLogSummary])
def list_audit(
    entity: str | None = Query(default=None, min_length=1, max_length=60),
    action: str | None = Query(default=None, min_length=1, max_length=80),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> list[AuditLogSummary]:
    rows = audit_service.list_audit_logs(
        db,
        entity=entity,
        action=action,
        limit=limit,
        offset=offset,
    )
    return [
        AuditLogSummary(
            id=entry.id,
            actor_id=entry.actor_id,
            actor_name=actor_name,
            action=entry.action,
            entity=entry.entity,
            entity_id=entry.entity_id,
            meta_json=entry.meta_json,
            created_at=entry.created_at,
        )
        for entry, actor_name in rows
    ]
