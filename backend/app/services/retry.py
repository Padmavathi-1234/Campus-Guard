"""Delivery retry processor with exponential backoff and worker loop (ADR-019).

Gate rule (P4b-T05): this module operates strictly on existing Delivery rows and never
imports incident or decision creation modules.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.db import make_engine
from app.models import Delivery, DeliveryStatus
from app.services.notifications import deliver_single_in_app

logger = logging.getLogger(__name__)


def process_due_deliveries(
    db: Session,
    now: datetime | None = None,
    *,
    settings: Settings | None = None,
    batch_size: int = 100,
    transport: Callable[[Delivery], None] | None = None,
) -> int:
    """Process due PENDING/FAILED deliveries up to ``batch_size`` and return count."""

    effective_settings = settings or Settings()
    current_time = now or datetime.now(UTC)

    statement = (
        select(Delivery)
        .where(
            Delivery.status.in_((DeliveryStatus.PENDING, DeliveryStatus.FAILED)),
            or_(
                Delivery.next_attempt_at.is_(None),
                Delivery.next_attempt_at <= current_time,
            ),
        )
        .order_by(Delivery.next_attempt_at.asc().nulls_first(), Delivery.id.asc())
        .limit(batch_size)
    )
    due = list(db.scalars(statement))

    processed = 0
    for delivery in due:
        try:
            deliver_single_in_app(
                db,
                delivery,
                settings=effective_settings,
                now=current_time,
                transport=transport,
            )
            db.commit()
            processed += 1
        except Exception:
            db.rollback()
            logger.exception(
                "Unexpected error while retrying delivery",
                extra={"delivery_id": delivery.id},
            )
    return processed


def run_once(settings: Settings | None = None) -> int:
    """Open a database session and process one batch of due deliveries."""

    effective_settings = settings or Settings()
    engine = make_engine(effective_settings.database_url)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    try:
        with factory() as session:
            return process_due_deliveries(session, settings=effective_settings)
    finally:
        engine.dispose()


if __name__ == "__main__":
    count = run_once()
    print(f"Processed {count} due deliveries.")
