"""Operator-only dead-letter queue routes (ADR-019)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User, UserRole
from app.rbac import require_roles
from app.schemas import DeadLetterSummary
from app.services import dead_letters as dead_letters_service

router = APIRouter(prefix="/dead-letters", tags=["dead-letters"])

_OPERATOR_ONLY = require_roles(UserRole.OPERATOR)


def _to_summary(
    dead_letter,
    *,
    user_name: str | None = None,
    alert_type=None,
) -> DeadLetterSummary:
    return DeadLetterSummary(
        id=dead_letter.id,
        delivery_id=dead_letter.delivery_id,
        alert_id=dead_letter.alert_id,
        alert_type=alert_type,
        user_id=dead_letter.user_id,
        user_name=user_name,
        channel=dead_letter.channel,
        final_error=dead_letter.final_error,
        attempt_count=dead_letter.attempt_count,
        created_at=dead_letter.created_at,
        redriven_at=dead_letter.redriven_at,
    )


@router.get("", response_model=list[DeadLetterSummary])
def list_dead_letters(
    alert_id: int | None = Query(default=None, gt=0),
    status: Literal["open", "redriven"] | None = Query(default=None),
    _: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> list[DeadLetterSummary]:
    rows = dead_letters_service.list_dead_letters(
        db,
        alert_id=alert_id,
        status=status,
    )
    return [
        _to_summary(dlq, user_name=user_name, alert_type=alert_type)
        for dlq, user_name, alert_type in rows
    ]


@router.post("/{dead_letter_id}/redrive", response_model=DeadLetterSummary)
def redrive_dead_letter(
    dead_letter_id: int,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> DeadLetterSummary:
    dlq, _ = dead_letters_service.redrive_dead_letter(db, operator, dead_letter_id)
    user = db.get(User, dlq.user_id)
    return _to_summary(
        dlq,
        user_name=user.name if user is not None else None,
        alert_type=dlq.alert.type if dlq.alert is not None else None,
    )
