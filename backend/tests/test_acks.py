"""Tests for alert visibility and idempotent acks (AC-ACK-2, AC-ACK-3, AC-RBAC-2, G5)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import (
    Acknowledgement,
    Alert,
    AlertStatus,
    AuditLog,
    Base,
    Incident,
    IncidentStatus,
    IncidentType,
    Severity,
    User,
    UserRole,
    Zone,
)
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="acks-test-secret",
        database_url="sqlite://",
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
        zone_a = Zone(name="Hostel A")
        zone_b = Zone(name="Library")
        session.add_all([zone_a, zone_b])
        session.flush()

        student_a = User(
            name="Student A",
            email="student.a@example.test",
            role=UserRole.STUDENT,
            zone_id=zone_a.id,
            password_hash="x",
        )
        staff_a = User(
            name="Staff A",
            email="staff.a@example.test",
            role=UserRole.STAFF,
            zone_id=zone_a.id,
            password_hash="x",
        )
        student_b = User(
            name="Student B",
            email="student.b@example.test",
            role=UserRole.STUDENT,
            zone_id=zone_b.id,
            password_hash="x",
        )
        operator = User(
            name="Operator One",
            email="operator@example.test",
            role=UserRole.OPERATOR,
            zone_id=None,
            password_hash="x",
        )
        session.add_all([student_a, staff_a, student_b, operator])
        session.flush()

        inc_active_a = Incident(
            reporter_id=student_a.id,
            type=IncidentType.FIRE,
            zone_id=zone_a.id,
            location_detail="Corridor A",
            description="Smoke detected.",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        inc_resolved_a = Incident(
            reporter_id=student_a.id,
            type=IncidentType.FLOOD,
            zone_id=zone_a.id,
            location_detail="Basement",
            description="Pipe burst.",
            suggested_severity=Severity.MEDIUM,
            status=IncidentStatus.APPROVED,
        )
        inc_campus = Incident(
            reporter_id=student_b.id,
            type=IncidentType.POWER,
            zone_id=zone_b.id,
            location_detail="Main block",
            description="Outage.",
            suggested_severity=Severity.LOW,
            status=IncidentStatus.APPROVED,
        )
        session.add_all([inc_active_a, inc_resolved_a, inc_campus])
        session.flush()

        alert_a = Alert(
            incident_id=inc_active_a.id,
            type=IncidentType.FIRE,
            severity=Severity.HIGH,
            instructions="Exit Hostel A immediately.",
            zone_id=zone_a.id,
            status=AlertStatus.ACTIVE,
            created_by=operator.id,
        )
        resolved_a = Alert(
            incident_id=inc_resolved_a.id,
            type=IncidentType.FLOOD,
            severity=Severity.MEDIUM,
            instructions="Avoid basement stairs.",
            zone_id=zone_a.id,
            status=AlertStatus.RESOLVED,
            created_by=operator.id,
        )
        campus_alert = Alert(
            incident_id=inc_campus.id,
            type=IncidentType.POWER,
            severity=Severity.LOW,
            instructions="Campus backup generators active.",
            zone_id=None,
            status=AlertStatus.ACTIVE,
            created_by=operator.id,
        )
        session.add_all([alert_a, resolved_a, campus_alert])
        session.commit()
        return {
            "zone_a": zone_a,
            "zone_b": zone_b,
            "student_a": student_a,
            "staff_a": staff_a,
            "student_b": student_b,
            "operator": operator,
            "alert_a": alert_a,
            "resolved_a": resolved_a,
            "campus_alert": campus_alert,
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


@pytest.mark.parametrize(
    ("actor_key", "expected_status"),
    [
        ("student_a", 200),
        ("staff_a", 200),
        ("operator", 403),
    ],
)
def test_acknowledge_rbac_matrix(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
    actor_key: str,
    expected_status: int,
) -> None:
    alert_a = fixtures["alert_a"]
    actor = fixtures[actor_key]
    assert isinstance(alert_a, Alert)
    assert isinstance(actor, User)

    unauth = client.post(f"/alerts/{alert_a.id}/acknowledge")
    assert unauth.status_code == 401

    resp = client.post(
        f"/alerts/{alert_a.id}/acknowledge",
        headers=_auth(actor, settings),
    )
    assert resp.status_code == expected_status


def test_acknowledge_is_idempotent_and_audits_only_once(
    client: TestClient,
    settings: Settings,
    session_factory,
    fixtures: dict[str, object],
) -> None:
    alert_a = fixtures["alert_a"]
    student_a = fixtures["student_a"]
    assert isinstance(alert_a, Alert)
    assert isinstance(student_a, User)

    first = client.post(
        f"/alerts/{alert_a.id}/acknowledge",
        headers=_auth(student_a, settings),
    )
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["alert_id"] == alert_a.id
    assert first_body["user_id"] == student_a.id

    second = client.post(
        f"/alerts/{alert_a.id}/acknowledge",
        headers=_auth(student_a, settings),
    )
    assert second.status_code == 200
    second_body = second.json()
    assert second_body["id"] == first_body["id"]
    assert second_body["created_at"] == first_body["created_at"]

    with session_factory() as session:
        assert (
            session.query(Acknowledgement)
            .filter_by(alert_id=alert_a.id, user_id=student_a.id)
            .count()
            == 1
        )
        assert (
            session.query(AuditLog)
            .filter_by(action="alert.acknowledge", entity="alert", entity_id=str(alert_a.id))
            .count()
            == 1
        )


def test_cross_zone_or_unknown_ack_returns_404_and_resolved_returns_409(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
) -> None:
    alert_a = fixtures["alert_a"]
    resolved_a = fixtures["resolved_a"]
    campus_alert = fixtures["campus_alert"]
    student_a = fixtures["student_a"]
    student_b = fixtures["student_b"]
    assert isinstance(alert_a, Alert)
    assert isinstance(resolved_a, Alert)
    assert isinstance(campus_alert, Alert)
    assert isinstance(student_a, User)
    assert isinstance(student_b, User)

    cross_zone = client.post(
        f"/alerts/{alert_a.id}/acknowledge",
        headers=_auth(student_b, settings),
    )
    assert cross_zone.status_code == 404

    unknown = client.post(
        "/alerts/999999/acknowledge",
        headers=_auth(student_a, settings),
    )
    assert unknown.status_code == 404

    resolved = client.post(
        f"/alerts/{resolved_a.id}/acknowledge",
        headers=_auth(student_a, settings),
    )
    assert resolved.status_code == 409

    campus = client.post(
        f"/alerts/{campus_alert.id}/acknowledge",
        headers=_auth(student_b, settings),
    )
    assert campus.status_code == 200


def test_acknowledge_handles_unique_constraint_race_idempotently(
    session_factory,
    fixtures: dict[str, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services import acks as acks_service
    from sqlalchemy.exc import IntegrityError

    alert_a = fixtures["alert_a"]
    student_a = fixtures["student_a"]
    assert isinstance(alert_a, Alert)
    assert isinstance(student_a, User)

    with session_factory() as pre_session:
        pre_existing = Acknowledgement(alert_id=alert_a.id, user_id=student_a.id)
        pre_session.add(pre_existing)
        pre_session.commit()
        pre_id = pre_existing.id

    with session_factory() as session:
        original_scalar = session.scalar
        first_check_skipped = {"done": False}

        def _simulate_race_miss(statement, *args, **kwargs):
            if not first_check_skipped["done"]:
                first_check_skipped["done"] = True
                return None
            return original_scalar(statement, *args, **kwargs)

        monkeypatch.setattr(session, "scalar", _simulate_race_miss)

        original_flush = session.flush

        def _raise_once_on_ack(*args, **kwargs):
            raise IntegrityError("INSERT", {}, Exception("UNIQUE constraint failed"))

        monkeypatch.setattr(session, "flush", _raise_once_on_ack)
        try:
            ack, created = acks_service.acknowledge(session, student_a, alert_a.id)
        finally:
            monkeypatch.setattr(session, "flush", original_flush)

        assert created is False
        assert ack.id == pre_id
        assert session.query(AuditLog).filter_by(action="alert.acknowledge").count() == 0
