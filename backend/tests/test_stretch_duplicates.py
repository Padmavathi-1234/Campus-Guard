"""Tests for P6 #49 duplicate grouping (AC-STR-2, G2, G6)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import (
    Alert,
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
        jwt_secret="duplicates-test-secret",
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
        operator = User(
            name="Operator One",
            email="operator@example.test",
            role=UserRole.OPERATOR,
            zone_id=None,
            password_hash="x",
        )
        session.add_all([student_a, operator])
        session.flush()

        parent_approved = Incident(
            reporter_id=student_a.id,
            type=IncidentType.FIRE,
            zone_id=zone_a.id,
            location_detail="North stairs",
            description="Smoke on stairs.",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        child_pending = Incident(
            reporter_id=student_a.id,
            type=IncidentType.FIRE,
            zone_id=zone_a.id,
            location_detail="North stairs 2F",
            description="Same smoke report.",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.PENDING,
        )
        other_zone = Incident(
            reporter_id=student_a.id,
            type=IncidentType.FIRE,
            zone_id=zone_b.id,
            location_detail="Reading room",
            description="Smoke in Library.",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        rejected = Incident(
            reporter_id=student_a.id,
            type=IncidentType.OTHER,
            zone_id=zone_a.id,
            location_detail="Gate",
            description="False alarm.",
            suggested_severity=Severity.LOW,
            status=IncidentStatus.REJECTED,
        )
        session.add_all([parent_approved, child_pending, other_zone, rejected])
        session.commit()
        return {
            "zone_a": zone_a.id,
            "student_a": student_a,
            "operator": operator,
            "parent_approved": parent_approved,
            "child_pending": child_pending,
            "other_zone": other_zone,
            "rejected": rejected,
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


def test_only_operator_can_mark_duplicate(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
) -> None:
    student_a = fixtures["student_a"]
    parent = fixtures["parent_approved"]
    child = fixtures["child_pending"]
    assert isinstance(student_a, User)
    assert isinstance(parent, Incident)
    assert isinstance(child, Incident)

    assert (
        client.post(
            f"/incidents/{child.id}/duplicate",
            json={"duplicate_of_id": parent.id},
        ).status_code
        == 401
    )
    assert (
        client.post(
            f"/incidents/{child.id}/duplicate",
            headers=_auth(student_a, settings),
            json={"duplicate_of_id": parent.id},
        ).status_code
        == 403
    )


def test_duplicate_rules_and_alert_gate_409(
    client: TestClient,
    settings: Settings,
    session_factory,
    fixtures: dict[str, object],
) -> None:
    operator = fixtures["operator"]
    parent = fixtures["parent_approved"]
    child = fixtures["child_pending"]
    other_zone = fixtures["other_zone"]
    rejected = fixtures["rejected"]
    zone_a_id = fixtures["zone_a"]
    assert isinstance(operator, User)
    assert isinstance(parent, Incident)
    assert isinstance(child, Incident)
    assert isinstance(other_zone, Incident)
    assert isinstance(rejected, Incident)

    # Cannot mark duplicate of self -> 409
    assert (
        client.post(
            f"/incidents/{child.id}/duplicate",
            headers=_auth(operator, settings),
            json={"duplicate_of_id": child.id},
        ).status_code
        == 409
    )

    # Cross-zone duplicate rejected -> 409
    assert (
        client.post(
            f"/incidents/{child.id}/duplicate",
            headers=_auth(operator, settings),
            json={"duplicate_of_id": other_zone.id},
        ).status_code
        == 409
    )

    # Cannot mark duplicate of rejected incident -> 409
    assert (
        client.post(
            f"/incidents/{child.id}/duplicate",
            headers=_auth(operator, settings),
            json={"duplicate_of_id": rejected.id},
        ).status_code
        == 409
    )

    # Valid same-zone duplicate succeeds and records audit
    marked = client.post(
        f"/incidents/{child.id}/duplicate",
        headers=_auth(operator, settings),
        json={"duplicate_of_id": parent.id, "note": "Same smoke event"},
    )
    assert marked.status_code == 200
    assert marked.json()["status"] == "duplicate"
    assert marked.json()["duplicate_of_id"] == parent.id

    # Duplicate incident cannot be decided or turned into an alert -> 409
    assert (
        client.post(
            f"/incidents/{child.id}/decision",
            headers=_auth(operator, settings),
            json={"decision": "approved", "note": "Try override"},
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/alerts",
            headers=_auth(operator, settings),
            json={
                "incident_id": child.id,
                "severity": "high",
                "instructions": "Should fail.",
                "zone_id": zone_a_id,
            },
        ).status_code
        == 409
    )

    with session_factory() as session:
        assert session.query(Alert).count() == 0
        audits = (
            session.query(AuditLog)
            .filter(AuditLog.action == "incident.duplicate")
            .all()
        )
    assert len(audits) == 1
    assert audits[0].entity_id == str(child.id)
