"""Notification port, recipient resolution, and in-app delivery implementation (G4, G7, ADR-019)."""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Protocol, runtime_checkable

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import (
    Alert,
    AlertStatus,
    DeadLetter,
    Delivery,
    DeliveryChannel,
    DeliveryStatus,
    User,
    UserRole,
)
from app.services import audit

logger = logging.getLogger(__name__)

DELIVERY_ERROR_MAX_LENGTH = 500
_SECRET_PAIR_RE = re.compile(
    r"(?i)\b(password|secret|jwt_secret|token|api_key|authorization)\s*[:=]\s*\S+"
)
_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]+")
_TRACEBACK_RE = re.compile(r"(?is)\btraceback\s*\(most recent call last\).*")


@runtime_checkable
class NotificationPort(Protocol):
    """Port implemented by delivery adapters. Only in-app is active in the MVP (G7)."""

    def send(self, alert: Alert, recipients: Sequence[User]) -> list[Delivery]:
        """Deliver ``alert`` to ``recipients`` and return the resulting delivery records."""


def utc_now() -> datetime:
    return datetime.now(UTC)


def sanitize_delivery_error(exc: Exception | str) -> str:
    """Return a short single-line error message with no stack trace or secrets."""

    raw = str(exc) if isinstance(exc, Exception) else exc
    cleaned = _TRACEBACK_RE.sub("", raw)
    cleaned = _BEARER_RE.sub("Bearer [REDACTED]", cleaned)
    cleaned = _SECRET_PAIR_RE.sub(r"\1=[REDACTED]", cleaned)
    cleaned = " ".join(cleaned.split())
    if not cleaned:
        cleaned = type(exc).__name__ if isinstance(exc, Exception) else "Delivery failed."
    return cleaned[:DELIVERY_ERROR_MAX_LENGTH]


def compute_next_attempt_at(now: datetime, attempt_count: int, settings: Settings) -> datetime:
    """Exponential backoff capped at ``delivery_backoff_max_seconds``."""

    exponent = max(attempt_count - 1, 0)
    delay = min(
        settings.delivery_backoff_base_seconds * (2**exponent),
        settings.delivery_backoff_max_seconds,
    )
    return now + timedelta(seconds=delay)


def resolve_recipients(db: Session, alert: Alert) -> list[User]:
    """Return active users who should receive deliveries for ``alert`` (G4)."""

    if alert.zone_id is None:
        statement = (
            select(User)
            .where(
                User.is_active.is_(True),
                User.role.in_((UserRole.STUDENT, UserRole.STAFF, UserRole.OPERATOR)),
            )
            .order_by(User.id)
        )
        return list(db.scalars(statement))

    # Operators see all active alerts in active-alert views, but zone-scoped
    # deliveries are created only for active students and staff in that zone.
    statement = (
        select(User)
        .where(
            User.is_active.is_(True),
            User.role.in_((UserRole.STUDENT, UserRole.STAFF)),
            User.zone_id == alert.zone_id,
        )
        .order_by(User.id)
    )
    return list(db.scalars(statement))


def enqueue_deliveries(
    db: Session,
    alert: Alert,
    recipients: Sequence[User],
    *,
    channel: DeliveryChannel = DeliveryChannel.IN_APP,
) -> list[Delivery]:
    """Create PENDING delivery rows idempotently for ``alert`` and ``recipients``."""

    seen_user_ids: set[int] = set()
    deliveries: list[Delivery] = []

    for recipient in recipients:
        if recipient.id in seen_user_ids:
            continue
        seen_user_ids.add(recipient.id)

        existing = db.scalar(
            select(Delivery).where(
                Delivery.alert_id == alert.id,
                Delivery.user_id == recipient.id,
                Delivery.channel == channel,
            )
        )
        if existing is not None:
            deliveries.append(existing)
            continue

        delivery = Delivery(
            alert_id=alert.id,
            user_id=recipient.id,
            channel=channel,
            status=DeliveryStatus.PENDING,
            attempt_count=0,
        )
        try:
            with db.begin_nested():
                db.add(delivery)
                db.flush()
            deliveries.append(delivery)
        except IntegrityError:
            existing_after_race = db.scalar(
                select(Delivery).where(
                    Delivery.alert_id == alert.id,
                    Delivery.user_id == recipient.id,
                    Delivery.channel == channel,
                )
            )
            if existing_after_race is not None:
                deliveries.append(existing_after_race)
            else:
                raise

    return deliveries


def _park_dead_letter(
    db: Session,
    delivery: Delivery,
    *,
    error_message: str,
) -> DeadLetter:
    existing = db.scalar(select(DeadLetter).where(DeadLetter.delivery_id == delivery.id))
    if existing is not None:
        if existing.redriven_at is None:
            return existing
        existing.redriven_at = None
        existing.final_error = error_message
        existing.attempt_count = delivery.attempt_count
        db.flush()
        audit.record(
            db,
            action="delivery.dead_letter",
            actor_id=None,
            entity="dead_letter",
            entity_id=existing.id,
            meta={
                "delivery_id": delivery.id,
                "alert_id": delivery.alert_id,
                "user_id": delivery.user_id,
                "attempt_count": delivery.attempt_count,
            },
        )
        return existing

    dead_letter = DeadLetter(
        delivery_id=delivery.id,
        alert_id=delivery.alert_id,
        user_id=delivery.user_id,
        channel=delivery.channel,
        final_error=error_message,
        attempt_count=delivery.attempt_count,
    )
    db.add(dead_letter)
    db.flush()

    audit.record(
        db,
        action="delivery.dead_letter",
        actor_id=None,
        entity="dead_letter",
        entity_id=dead_letter.id,
        meta={
            "delivery_id": delivery.id,
            "alert_id": delivery.alert_id,
            "user_id": delivery.user_id,
            "attempt_count": delivery.attempt_count,
        },
    )
    return dead_letter


def deliver_single_in_app(
    db: Session,
    delivery: Delivery,
    *,
    settings: Settings | None = None,
    now: datetime | None = None,
    transport: Callable[[Delivery], None] | None = None,
) -> Delivery:
    """Execute one delivery attempt and update status, backoff, or DLQ state."""

    effective_settings = settings or Settings()
    current_time = now or utc_now()

    if delivery.status in {
        DeliveryStatus.DELIVERED,
        DeliveryStatus.CANCELLED,
        DeliveryStatus.DEAD,
    }:
        return delivery

    alert = db.get(Alert, delivery.alert_id)
    if alert is not None and alert.status is AlertStatus.RESOLVED:
        delivery.status = DeliveryStatus.CANCELLED
        delivery.next_attempt_at = None
        db.flush()
        audit.record(
            db,
            action="delivery.cancelled",
            actor_id=None,
            entity="delivery",
            entity_id=delivery.id,
            meta={"alert_id": delivery.alert_id, "reason": "alert_resolved"},
        )
        return delivery

    try:
        if transport is not None:
            transport(delivery)
        elif (
            effective_settings.fault_injection_enabled
            and effective_settings.app_env == "development"
        ):
            raise RuntimeError("Development fault injection triggered.")

        delivery.status = DeliveryStatus.DELIVERED
        delivery.attempt_count += 1
        delivery.delivered_at = current_time
        delivery.last_error = None
        delivery.next_attempt_at = None
        db.flush()
    except Exception as exc:
        delivery.attempt_count += 1
        error_message = sanitize_delivery_error(exc)
        delivery.last_error = error_message

        logger.warning(
            "In-app delivery attempt failed",
            extra={
                "delivery_id": delivery.id,
                "alert_id": delivery.alert_id,
                "attempt_count": delivery.attempt_count,
            },
        )

        if delivery.attempt_count >= effective_settings.delivery_max_attempts:
            delivery.status = DeliveryStatus.DEAD
            delivery.next_attempt_at = None
            db.flush()
            _park_dead_letter(db, delivery, error_message=error_message)
        else:
            delivery.status = DeliveryStatus.FAILED
            delivery.next_attempt_at = compute_next_attempt_at(
                current_time,
                delivery.attempt_count,
                effective_settings,
            )
            db.flush()

    return delivery


class InAppNotifier:
    """In-app notification adapter writing Delivery rows (G7)."""

    def __init__(
        self,
        db: Session,
        *,
        settings: Settings | None = None,
        now: datetime | None = None,
        transport: Callable[[Delivery], None] | None = None,
    ) -> None:
        self.db = db
        self.settings = settings or Settings()
        self.now = now
        self.transport = transport

    def send(self, alert: Alert, recipients: Sequence[User]) -> list[Delivery]:
        deliveries = enqueue_deliveries(
            self.db,
            alert,
            recipients,
            channel=DeliveryChannel.IN_APP,
        )
        for delivery in deliveries:
            deliver_single_in_app(
                self.db,
                delivery,
                settings=self.settings,
                now=self.now,
                transport=self.transport,
            )
        return deliveries
