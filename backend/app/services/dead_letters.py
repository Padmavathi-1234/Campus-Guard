"""Dead-letter queue inspection, idempotent redrive, and resolve cancellation (ADR-019).

Gate rule (P4b-T05): this module operates strictly on Delivery and DeadLetter rows and
never imports incident or decision creation modules.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Alert,
    AlertStatus,
    DeadLetter,
    Delivery,
    DeliveryStatus,
    IncidentType,
    User,
    UserRole,
)
from app.services import audit


def list_dead_letters(
    db: Session,
    *,
    alert_id: int | None = None,
    status: Literal["open", "redriven"] | None = None,
) -> list[tuple[DeadLetter, str | None, IncidentType | None]]:
    """Return newest-first dead-letter rows with recipient name and alert type."""

    statement = (
        select(DeadLetter, User.name, Alert.type)
        .outerjoin(User, DeadLetter.user_id == User.id)
        .outerjoin(Alert, DeadLetter.alert_id == Alert.id)
        .order_by(DeadLetter.created_at.desc(), DeadLetter.id.desc())
    )
    if alert_id is not None:
        statement = statement.where(DeadLetter.alert_id == alert_id)
    if status == "open":
        statement = statement.where(DeadLetter.redriven_at.is_(None))
    elif status == "redriven":
        statement = statement.where(DeadLetter.redriven_at.is_not(None))
    return list(db.execute(statement).all())


def redrive_dead_letter(
    db: Session,
    operator: User,
    dead_letter_id: int,
    *,
    now: datetime | None = None,
) -> tuple[DeadLetter, bool]:
    """Reset an exhausted delivery back to PENDING idempotently (operator only, AC-DLQ-3)."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    dead_letter = db.get(DeadLetter, dead_letter_id)
    if dead_letter is None:
        raise HTTPException(status_code=404, detail="Dead letter not found.")

    alert = db.get(Alert, dead_letter.alert_id)
    if alert is not None and alert.status is AlertStatus.RESOLVED:
        raise HTTPException(
            status_code=409,
            detail="Resolved alerts cannot be redriven.",
        )

    if dead_letter.redriven_at is not None:
        return dead_letter, False

    current_time = now or datetime.now(UTC)
    delivery = db.get(Delivery, dead_letter.delivery_id)
    if delivery is None:
        raise HTTPException(status_code=404, detail="Delivery record not found.")

    delivery.status = DeliveryStatus.PENDING
    delivery.attempt_count = 0
    delivery.last_error = None
    delivery.next_attempt_at = current_time
    delivery.delivered_at = None

    dead_letter.redriven_at = current_time
    db.flush()

    audit.record(
        db,
        action="dead_letter.redrive",
        actor_id=operator.id,
        entity="dead_letter",
        entity_id=dead_letter.id,
        meta={"delivery_id": delivery.id, "alert_id": dead_letter.alert_id},
    )
    db.commit()
    db.refresh(dead_letter)
    return dead_letter, True


def cancel_deliveries_for_alert(
    db: Session,
    *,
    alert_id: int,
    actor_id: int | None,
) -> int:
    """Cancel PENDING and FAILED deliveries when an alert resolves; audit if any changed."""

    in_flight = list(
        db.scalars(
            select(Delivery).where(
                Delivery.alert_id == alert_id,
                Delivery.status.in_((DeliveryStatus.PENDING, DeliveryStatus.FAILED)),
            )
        )
    )
    for delivery in in_flight:
        delivery.status = DeliveryStatus.CANCELLED
        delivery.next_attempt_at = None

    if in_flight:
        audit.record(
            db,
            action="delivery.cancelled_on_resolve",
            actor_id=actor_id,
            entity="alert",
            entity_id=alert_id,
            meta={"cancelled_count": len(in_flight)},
        )
    return len(in_flight)
