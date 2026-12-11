"""Tests for development-only fault injection, FlakyNotifier double, and P4b gate rules."""

from __future__ import annotations

import ast
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest
from app.config import Settings
from app.db import make_engine
from app.models import (
    Alert,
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
from app.services.notifications import InAppNotifier, NotificationPort
from app.services.retry import process_due_deliveries
from pydantic import ValidationError
from sqlalchemy.orm import Session, sessionmaker


class FlakyNotifier:
    """Test double failing the first ``failures_before_success`` calls per user."""

    def __init__(
        self, db: Session, *, failures_before_success: int = 1, settings: Settings
    ) -> None:
        self.failures_before_success = failures_before_success
        self._attempts: dict[int, int] = {}
        self._delegate = InAppNotifier(db, settings=settings, transport=self._transport)

    def _transport(self, delivery: Delivery) -> None:
        count = self._attempts.get(delivery.user_id, 0) + 1
        self._attempts[delivery.user_id] = count
        if count <= self.failures_before_success:
            raise RuntimeError(f"FlakyNotifier injected failure #{count}")

    def send(self, alert: Alert, recipients: Sequence[User]) -> list[Delivery]:
        return self._delegate.send(alert, recipients)


@pytest.fixture
def session_factory():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.mark.parametrize("env", ["production", "test"])
def test_fault_injection_cannot_be_enabled_outside_development(env: str) -> None:
    with pytest.raises(ValidationError, match="FAULT_INJECTION_ENABLED"):
        Settings(
            app_env=env,
            jwt_secret="non-dev-secret",
            fault_injection_enabled=True,
            _env_file=None,
        )


def test_development_fault_injection_and_flaky_notifier_behavior(session_factory) -> None:
    dev_settings = Settings(
        app_env="development",
        jwt_secret="dev-secret",
        fault_injection_enabled=True,
        delivery_max_attempts=3,
        _env_file=None,
    )
    with session_factory() as session:
        zone = Zone(name="Hostel A")
        session.add(zone)
        session.flush()
        student = User(
            name="Student A",
            email="student@example.test",
            role=UserRole.STUDENT,
            zone_id=zone.id,
            password_hash="x",
        )
        operator = User(
            name="Operator",
            email="op@example.test",
            role=UserRole.OPERATOR,
            zone_id=None,
            password_hash="x",
        )
        session.add_all([student, operator])
        session.flush()
        incident = Incident(
            reporter_id=student.id,
            type=IncidentType.FIRE,
            zone_id=zone.id,
            location_detail="Lab",
            description="Smoke",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        session.add(incident)
        session.flush()
        alert = Alert(
            incident_id=incident.id,
            type=IncidentType.FIRE,
            severity=Severity.HIGH,
            instructions="Evacuate",
            zone_id=zone.id,
            created_by=operator.id,
        )
        session.add(alert)
        session.commit()

        flaky = FlakyNotifier(session, failures_before_success=1, settings=dev_settings)
        assert isinstance(flaky, NotificationPort)
        first = flaky.send(alert, [student])
        assert first[0].status is DeliveryStatus.FAILED
        second = flaky.send(alert, [student])
        assert second[0].status is DeliveryStatus.DELIVERED

        # Development fault injector triggers when enabled without custom transport.
        user2 = User(
            name="Student B",
            email="student.b@example.test",
            role=UserRole.STUDENT,
            zone_id=zone.id,
            password_hash="x",
        )
        session.add(user2)
        session.flush()
        injected = InAppNotifier(session, settings=dev_settings).send(alert, [user2])
        assert injected[0].status is DeliveryStatus.FAILED
        assert injected[0].last_error == "Development fault injection triggered."


def test_retry_worker_survives_unexpected_exception(session_factory) -> None:
    test_settings = Settings(
        app_env="test",
        jwt_secret="fault-secret",
        delivery_max_attempts=3,
        _env_file=None,
    )
    t0 = datetime(2026, 12, 11, 10, 0, 0, tzinfo=UTC)
    with session_factory() as session:
        zone = Zone(name="Hostel A")
        session.add(zone)
        session.flush()
        student = User(
            name="Student A",
            email="s@example.test",
            role=UserRole.STUDENT,
            zone_id=zone.id,
            password_hash="x",
        )
        operator = User(
            name="Operator",
            email="op@example.test",
            role=UserRole.OPERATOR,
            zone_id=None,
            password_hash="x",
        )
        session.add_all([student, operator])
        session.flush()
        incident = Incident(
            reporter_id=student.id,
            type=IncidentType.FIRE,
            zone_id=zone.id,
            location_detail="Lab",
            description="Smoke",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        session.add(incident)
        session.flush()
        alert = Alert(
            incident_id=incident.id,
            type=IncidentType.FIRE,
            severity=Severity.HIGH,
            instructions="Evacuate",
            zone_id=zone.id,
            created_by=operator.id,
        )
        session.add(alert)
        session.flush()
        delivery = Delivery(
            alert_id=alert.id,
            user_id=student.id,
            channel=DeliveryChannel.IN_APP,
            status=DeliveryStatus.PENDING,
            next_attempt_at=t0,
        )
        session.add(delivery)
        session.commit()

        def _exploding_transport(_delivery: Delivery) -> None:
            raise RuntimeError("Unhandled transport crash")

        processed = process_due_deliveries(
            session,
            now=t0,
            settings=test_settings,
            transport=_exploding_transport,
        )
        assert processed == 1
        session.refresh(delivery)
        assert delivery.status is DeliveryStatus.FAILED
        assert delivery.last_error == "Unhandled transport crash"


def test_retry_and_dead_letters_never_import_incident_or_decision_code() -> None:
    services_dir = Path(__file__).resolve().parents[1] / "app" / "services"
    forbidden_modules = {"app.services.incidents", "app.services.alerts"}
    forbidden_models = {"Incident", "Decision"}

    for filename in ("retry.py", "dead_letters.py"):
        file_path = services_dir / filename
        tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name not in forbidden_modules
                    assert "incidents" not in alias.name
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module not in forbidden_modules
                assert "incidents" not in node.module
                if node.module == "app.models":
                    imported = {alias.name for alias in node.names}
                    assert forbidden_models.isdisjoint(imported)
