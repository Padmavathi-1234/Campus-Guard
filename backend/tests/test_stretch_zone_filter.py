"""Tests for P6 #50 operator zone filter and scope protection (AC-STR-3, G3, G4)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import (
    Alert,
    AlertStatus,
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
        jwt_secret="zone-filter-test-secret",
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
        session.add_all([student_a, student_b, operator])
        session.flush()

        inc_a = Incident(
            reporter_id=student_a.id,
            type=IncidentType.FIRE,
            zone_id=zone_a.id,
            location_detail="Room 1",
            description="Zone A incident",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        inc_b = Incident(
            reporter_id=student_b.id,
            type=IncidentType.FLOOD,
            zone_id=zone_b.id,
            location_detail="Basement",
            description="Zone B incident",
            suggested_severity=Severity.MEDIUM,
            status=IncidentStatus.PENDING,
        )
        inc_a_pending = Incident(
            reporter_id=student_a.id,
            type=IncidentType.POWER,
            zone_id=zone_a.id,
            location_detail="Wing B",
            description="Zone A pending",
            suggested_severity=Severity.LOW,
            status=IncidentStatus.PENDING,
        )
        session.add_all([inc_a, inc_b, inc_a_pending])
        session.flush()

        alert_a = Alert(
            incident_id=inc_a.id,
            type=IncidentType.FIRE,
            severity=Severity.HIGH,
            instructions="Zone A alert",
            zone_id=zone_a.id,
            status=AlertStatus.ACTIVE,
            created_by=operator.id,
        )
        session.add(alert_a)
        session.commit()
        return {
            "zone_a": zone_a.id,
            "zone_b": zone_b.id,
            "student_a": student_a,
            "operator": operator,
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


def test_operator_queue_and_alerts_accept_zone_id_filter(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
) -> None:
    operator = fixtures["operator"]
    zone_a = fixtures["zone_a"]
    zone_b = fixtures["zone_b"]
    assert isinstance(operator, User)

    queue_b = client.get(
        f"/incidents?status=pending&zone_id={zone_b}",
        headers=_auth(operator, settings),
    )
    assert queue_b.status_code == 200
    assert [item["zone_id"] for item in queue_b.json()] == [zone_b]

    alerts_a = client.get(
        f"/alerts?zone_id={zone_a}", headers=_auth(operator, settings)
    )
    assert alerts_a.status_code == 200
    assert [item["zone_id"] for item in alerts_a.json()] == [zone_a]

    alerts_b = client.get(
        f"/alerts?zone_id={zone_b}", headers=_auth(operator, settings)
    )
    assert alerts_b.status_code == 200
    assert alerts_b.json() == []


def test_student_cannot_widen_scope_via_zone_filter(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
) -> None:
    student_a = fixtures["student_a"]
    zone_a = fixtures["zone_a"]
    zone_b = fixtures["zone_b"]
    assert isinstance(student_a, User)

    # Asking for own zone works and stays within own scope
    own = client.get(
        f"/alerts/active?zone_id={zone_a}", headers=_auth(student_a, settings)
    )
    assert own.status_code == 200
    assert [item["zone_id"] for item in own.json()] == [zone_a]

    # Asking for another zone is refused with 403 (G3, G4, AC-STR-3)
    cross = client.get(
        f"/alerts/active?zone_id={zone_b}", headers=_auth(student_a, settings)
    )
    assert cross.status_code == 403
