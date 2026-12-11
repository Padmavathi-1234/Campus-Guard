"""Voluntary safety updates endpoints (P6 #51)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import SafetyUpdate, User, UserRole
from app.rbac import current_user, require_roles
from app.schemas import SafetyUpdateCreate, SafetyUpdateSummary
from app.services.safety_updates import list_safety_updates, publish_safety_update

router = APIRouter(prefix="/safety-updates", tags=["safety-updates"])
_OPERATOR_ONLY = require_roles(UserRole.OPERATOR)


def _to_summary(update: SafetyUpdate) -> SafetyUpdateSummary:
    return SafetyUpdateSummary(
        id=update.id,
        title=update.title,
        body=update.body,
        zone_id=update.zone_id,
        zone_name=update.zone.name if update.zone is not None else None,
        campus_wide=update.campus_wide,
        created_at=update.created_at,
    )


@router.post(
    "",
    response_model=SafetyUpdateSummary,
    status_code=status.HTTP_201_CREATED,
)
def create_safety_update(
    body: SafetyUpdateCreate,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> SafetyUpdateSummary:
    return _to_summary(publish_safety_update(db, operator, body))


@router.get("", response_model=list[SafetyUpdateSummary])
def read_safety_updates(
    zone_id: int | None = Query(default=None, gt=0),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> list[SafetyUpdateSummary]:
    return [
        _to_summary(item)
        for item in list_safety_updates(db, user, requested_zone_id=zone_id)
    ]
