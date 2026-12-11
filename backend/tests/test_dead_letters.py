"""Tests for dead-letter exhaustion, listing, RBAC, and idempotent redrive (AC-DLQ-2, AC-DLQ-3)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import (
    Alert,
    AlertStatus,
    AuditLog,
    Base,
    DeadLetter,
    Delivery,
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
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="dlq-test-secret",
        database_url="sqlite://",
        delivery_max_attempts=2,
        delivery_backoff_base_seconds=5.0,
        delivery_backoff_max_seconds=30.0,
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
def fixtures(session_factory) -> dict[str, object]:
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
        staff = User(
            name="Staff A",
            email="staff@example.test",
            role=UserRole.STAFF,
            zone_id=zone.id,
            password_hash="x",
        )
        operator = User(
            name="Operator One",
            email="operator@example.test",
            role=UserRole.OPERATOR,
            zone_id=None,
            password_hash="x",
        )
        session.add_all([student, staff, operator])
        session.flush()

        incident = Incident(
            reporter_id=student.id,
            type=IncidentType.FIRE,
            zone_id=zone.id,
            location_detail="Block A",
            description="Alarm triggered.",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        session.add(incident)
        session.commit()
        return {
            "zone": zone,
            "student": student,
            "staff": staff,
            "operator": operator,
            "incident": incident,
        }


@pytest.fixture
def client(settings: Settings, session_factory) -> Iterator[TestClient]:
    app = create_app(settings)

    def _override_get_db() -> Iterator[Session]:
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client


def _auth(user: User, settings: Settings) -> dict[str, str]:
    return {"Authorization": f"Bearer {issue_token(user, settings=settings)}"}


def _create_dead_letter(
    session_factory, fixtures: dict[str, object], settings: Settings
) -> tuple[int, int]:
    zone = fixtures["zone"]
    student = fixtures["student"]
    operator = fixtures["operator"]
    incident = fixtures["incident"]
    assert isinstance(zone, Zone)
    assert isinstance(student, User)
    assert isinstance(operator, User)
    assert isinstance(incident, Incident)

    def _always_fail_student(delivery: Delivery) -> None:
        if delivery.user_id == student.id:
            raise RuntimeError("Downstream local queue unavailable")

    t0 = datetime(2026, 12, 11, 10, 0, 0, tzinfo=UTC)
    with session_factory() as session:
        notifier = InAppNotifier(session, settings=settings, now=t0, transport=_always_fail_student)
        alert = alerts_service.create_alert(
            session,
            operator,
            AlertCreate(
                incident_id=incident.id,
                severity=Severity.HIGH,
                instructions="Evacuate Block A.",
                zone_id=zone.id,
                campus_wide=False,
            ),
            notifier=notifier,
            settings=settings,
        )
        alert_id = alert.id

    with session_factory() as session:
        processed = process_due_deliveries(
            session,
            now=t0 + timedelta(seconds=10),
            settings=settings,
            transport=_always_fail_student,
        )
        assert processed == 1
        dlq = session.query(DeadLetter).one()
        return alert_id, dlq.id


def test_exhausted_delivery_creates_single_dead_letter_and_system_audit(
    session_factory, fixtures: dict[str, object], settings: Settings
) -> None:
    alert_id, dlq_id = _create_dead_letter(session_factory, fixtures, settings)

    with session_factory() as session:
        dlq = session.get(DeadLetter, dlq_id)
        assert dlq is not None
        assert dlq.alert_id == alert_id
        assert dlq.attempt_count == 2
        assert dlq.final_error == "Downstream local queue unavailable"
        assert dlq.redriven_at is None

        delivery = session.get(Delivery, dlq.delivery_id)
        assert delivery is not None
        assert delivery.status is DeliveryStatus.DEAD

        audit_rows = (
            session.query(AuditLog)
            .filter_by(action="delivery.dead_letter", entity="dead_letter", entity_id=str(dlq.id))
            .all()
        )
        assert len(audit_rows) == 1
        assert audit_rows[0].actor_id is None


@pytest.mark.parametrize(
    ("actor_key", "expected_status"),
    [("student", 403), ("staff", 403), ("operator", 200)],
)
def test_dead_letters_rbac_matrix(
    client: TestClient,
    session_factory,
    fixtures: dict[str, object],
    settings: Settings,
    actor_key: str,
    expected_status: int,
) -> None:
    _, dlq_id = _create_dead_letter(session_factory, fixtures, settings)
    actor = fixtures[actor_key]
    assert isinstance(actor, User)

    assert client.get("/dead-letters").status_code == 401
    assert client.post(f"/dead-letters/{dlq_id}/redrive").status_code == 401

    assert (
        client.get("/dead-letters", headers=_auth(actor, settings)).status_code
        == expected_status
    )
    assert (
        client.post(f"/dead-letters/{dlq_id}/redrive", headers=_auth(actor, settings)).status_code
        == expected_status
    )


def test_dead_letter_list_filters_and_idempotent_redrive(
    client: TestClient,
    session_factory,
    fixtures: dict[str, object],
    settings: Settings,
) -> None:
    alert_id, dlq_id = _create_dead_letter(session_factory, fixtures, settings)
    operator = fixtures["operator"]
    assert isinstance(operator, User)
    op_headers = _auth(operator, settings)

    open_list = client.get(f"/dead-letters?alert_id={alert_id}&status=open", headers=op_headers)
    assert open_list.status_code == 200
    assert len(open_list.json()) == 1
    assert open_list.json()[0]["id"] == dlq_id
    assert open_list.json()[0]["redriven_at"] is None

    first_redrive = client.post(f"/dead-letters/{dlq_id}/redrive", headers=op_headers)
    assert first_redrive.status_code == 200
    assert first_redrive.json()["redriven_at"] is not None

    repeat_redrive = client.post(f"/dead-letters/{dlq_id}/redrive", headers=op_headers)
    assert repeat_redrive.status_code == 200
    assert repeat_redrive.json()["redriven_at"] == first_redrive.json()["redriven_at"]

    assert client.get("/dead-letters?status=open", headers=op_headers).json() == []
    assert len(client.get("/dead-letters?status=redriven", headers=op_headers).json()) == 1

    with session_factory() as session:
        delivery = (
            session.query(Delivery).filter_by(alert_id=alert_id).order_by(Delivery.id).first()
        )
        assert delivery is not None
        assert delivery.status is DeliveryStatus.PENDING
        assert delivery.attempt_count == 0
        assert (
            session.query(AuditLog)
            .filter_by(action="dead_letter.redrive", entity="dead_letter", entity_id=str(dlq_id))
            .count()
            == 1
        )

    assert client.post("/dead-letters/999999/redrive", headers=op_headers).status_code == 404


def test_redrive_refused_with_409_when_alert_resolved(
    client: TestClient,
    session_factory,
    fixtures: dict[str, object],
    settings: Settings,
) -> None:
    alert_id, dlq_id = _create_dead_letter(session_factory, fixtures, settings)
    operator = fixtures["operator"]
    assert isinstance(operator, User)

    with session_factory() as session:
        alert = session.get(Alert, alert_id)
        assert alert is not None
        alert.status = AlertStatus.RESOLVED
        session.commit()

    resp = client.post(
        f"/dead-letters/{dlq_id}/redrive",
        headers=_auth(operator, settings),
    )
    assert resp.status_code == 409
