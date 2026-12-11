"""Tests for delivery retry backoff, batch cap, and recovery (AC-DLQ-1, AC-DLQ-4)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from app.config import Settings
from app.db import make_engine
from app.models import (
    Alert,
    AlertStatus,
    Base,
    Delivery,
    DeliveryChannel,
    DeliveryStatus,
    Incident,
    IncidentStatus,
    IncidentType,
    Severity,
    User,
    UserRole,
    Zone,
)
from app.schemas import AlertCreate
from app.services import alerts as alerts_service
from app.services.notifications import InAppNotifier
from app.services.retry import process_due_deliveries
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="retry-test-secret",
        database_url="sqlite://",
        delivery_max_attempts=3,
        delivery_backoff_base_seconds=10.0,
        delivery_backoff_max_seconds=25.0,
        retry_worker_enabled=False,
        _env_file=None,
    )


@pytest.fixture
def session_factory():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def seed_users_and_incident(session_factory) -> dict[str, object]:
    with session_factory() as session:
        zone = Zone(name="Hostel A")
        session.add(zone)
        session.flush()

        s1 = User(
            name="Student 1",
            email="s1@example.test",
            role=UserRole.STUDENT,
            zone_id=zone.id,
            password_hash="x",
        )
        s2 = User(
            name="Student 2",
            email="s2@example.test",
            role=UserRole.STUDENT,
            zone_id=zone.id,
            password_hash="x",
        )
        op = User(
            name="Operator",
            email="op@example.test",
            role=UserRole.OPERATOR,
            zone_id=None,
            password_hash="x",
        )
        session.add_all([s1, s2, op])
        session.flush()

        incident = Incident(
            reporter_id=s1.id,
            type=IncidentType.FIRE,
            zone_id=zone.id,
            location_detail="Corridor",
            description="Smoke",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        session.add(incident)
        session.commit()
        return {"zone": zone, "s1": s1, "s2": s2, "op": op, "incident": incident}


def test_failed_delivery_retries_with_capped_exponential_backoff_and_recovers(
    session_factory, seed_users_and_incident: dict[str, object], settings: Settings
) -> None:
    zone = seed_users_and_incident["zone"]
    s1 = seed_users_and_incident["s1"]
    s2 = seed_users_and_incident["s2"]
    op = seed_users_and_incident["op"]
    incident = seed_users_and_incident["incident"]
    assert isinstance(zone, Zone)
    assert isinstance(s1, User)
    assert isinstance(s2, User)
    assert isinstance(op, User)
    assert isinstance(incident, Incident)

    t0 = datetime(2026, 12, 11, 10, 0, 0, tzinfo=UTC)
    attempts_for_s1 = {"count": 0}

    def _flaky_for_s1(delivery: Delivery) -> None:
        if delivery.user_id == s1.id:
            attempts_for_s1["count"] += 1
            if attempts_for_s1["count"] < 3:
                raise ConnectionError(f"Transient failure #{attempts_for_s1['count']}")

    with session_factory() as session:
        notifier = InAppNotifier(session, settings=settings, now=t0, transport=_flaky_for_s1)
        alert = alerts_service.create_alert(
            session,
            op,
            AlertCreate(
                incident_id=incident.id,
                severity=Severity.HIGH,
                instructions="Evacuate.",
                zone_id=zone.id,
                campus_wide=False,
            ),
            notifier=notifier,
            settings=settings,
        )
        alert_id = alert.id

    with session_factory() as session:
        d1 = session.query(Delivery).filter_by(alert_id=alert_id, user_id=s1.id).one()
        d2 = session.query(Delivery).filter_by(alert_id=alert_id, user_id=s2.id).one()
        assert d2.status is DeliveryStatus.DELIVERED
        assert d1.status is DeliveryStatus.FAILED
        assert d1.attempt_count == 1
        assert d1.next_attempt_at is not None
        assert d1.next_attempt_at.replace(tzinfo=UTC) == t0 + timedelta(seconds=10)

        # Too early: nothing processed before next_attempt_at.
        assert (
            process_due_deliveries(
                session,
                now=t0 + timedelta(seconds=9),
                settings=settings,
                transport=_flaky_for_s1,
            )
            == 0
        )

        # At t0 + 10s: attempt 2 fails, backoff doubles to 20s.
        t1 = t0 + timedelta(seconds=10)
        assert (
            process_due_deliveries(
                session,
                now=t1,
                settings=settings,
                transport=_flaky_for_s1,
            )
            == 1
        )
        session.refresh(d1)
        assert d1.status is DeliveryStatus.FAILED
        assert d1.attempt_count == 2
        assert d1.next_attempt_at.replace(tzinfo=UTC) == t1 + timedelta(seconds=20)

        # At t1 + 20s: attempt 3 succeeds -> DELIVERED, still single Delivery row.
        t2 = t1 + timedelta(seconds=20)
        assert (
            process_due_deliveries(
                session,
                now=t2,
                settings=settings,
                transport=_flaky_for_s1,
            )
            == 1
        )
        session.refresh(d1)
        assert d1.status is DeliveryStatus.DELIVERED
        assert d1.attempt_count == 3
        assert d1.last_error is None
        assert d1.next_attempt_at is None
        assert d1.delivered_at is not None
        assert session.query(Delivery).filter_by(alert_id=alert_id).count() == 2


def test_retry_respects_batch_cap_and_cancels_resolved_alert_deliveries(
    session_factory, seed_users_and_incident: dict[str, object], settings: Settings
) -> None:
    zone = seed_users_and_incident["zone"]
    s1 = seed_users_and_incident["s1"]
    s2 = seed_users_and_incident["s2"]
    op = seed_users_and_incident["op"]
    incident = seed_users_and_incident["incident"]
    assert isinstance(zone, Zone)
    assert isinstance(s1, User)
    assert isinstance(s2, User)
    assert isinstance(op, User)
    assert isinstance(incident, Incident)

    t0 = datetime(2026, 12, 11, 10, 0, 0, tzinfo=UTC)
    with session_factory() as session:
        alert = Alert(
            incident_id=incident.id,
            type=IncidentType.FIRE,
            severity=Severity.HIGH,
            instructions="Stay clear.",
            zone_id=zone.id,
            status=AlertStatus.ACTIVE,
            created_by=op.id,
        )
        session.add(alert)
        session.flush()
        d1 = Delivery(
            alert_id=alert.id,
            user_id=s1.id,
            channel=DeliveryChannel.IN_APP,
            status=DeliveryStatus.PENDING,
            next_attempt_at=t0,
        )
        d2 = Delivery(
            alert_id=alert.id,
            user_id=s2.id,
            channel=DeliveryChannel.IN_APP,
            status=DeliveryStatus.FAILED,
            attempt_count=1,
            next_attempt_at=t0,
        )
        session.add_all([d1, d2])
        session.commit()
        alert_id = alert.id

    with session_factory() as session:
        # Batch cap 1 processes only one delivery.
        assert process_due_deliveries(session, now=t0, settings=settings, batch_size=1) == 1
        # Resolve alert before remaining delivery retries -> next retry cancels it instead.
        alert_row = session.get(Alert, alert_id)
        assert alert_row is not None
        alert_row.status = AlertStatus.RESOLVED
        session.commit()

        assert process_due_deliveries(session, now=t0, settings=settings, batch_size=10) == 1
        d2_row = session.query(Delivery).filter_by(alert_id=alert_id, user_id=s2.id).one()
        assert d2_row.status is DeliveryStatus.CANCELLED
