"""Tests for P6 #48 assistance requests (AC-STR-1, G3, G4, G6)."""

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
    AssistanceRequest,
    AssistanceRequestStatus,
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
        jwt_secret="assistance-test-secret",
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

        inc_a = Incident(
            reporter_id=student_a.id,
            type=IncidentType.MEDICAL,
            zone_id=zone_a.id,
            location_detail="Room 101",
            description="Student injured.",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        inc_resolved = Incident(
            reporter_id=student_a.id,
            type=IncidentType.POWER,
            zone_id=zone_a.id,
            location_detail="Lobby",
            description="Power outage.",
            suggested_severity=Severity.LOW,
            status=IncidentStatus.APPROVED,
        )
        session.add_all([inc_a, inc_resolved])
        session.flush()

        alert_a = Alert(
            incident_id=inc_a.id,
            type=IncidentType.MEDICAL,
            severity=Severity.HIGH,
            instructions="Stay put if injured.",
            zone_id=zone_a.id,
            status=AlertStatus.ACTIVE,
            created_by=operator.id,
        )
        alert_resolved = Alert(
            incident_id=inc_resolved.id,
            type=IncidentType.POWER,
            severity=Severity.LOW,
            instructions="Power restored.",
            zone_id=zone_a.id,
            status=AlertStatus.RESOLVED,
            created_by=operator.id,
        )
        session.add_all([alert_a, alert_resolved])
        session.commit()
        return {
            "student_a": student_a,
            "staff_a": staff_a,
            "student_b": student_b,
            "operator": operator,
            "alert_a": alert_a,
            "alert_resolved": alert_resolved,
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


def test_assistance_request_rbac_and_visibility(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
) -> None:
    alert_a = fixtures["alert_a"]
    alert_resolved = fixtures["alert_resolved"]
    student_a = fixtures["student_a"]
    student_b = fixtures["student_b"]
    operator = fixtures["operator"]
    assert isinstance(alert_a, Alert)
    assert isinstance(alert_resolved, Alert)
    assert isinstance(student_a, User)
    assert isinstance(student_b, User)
    assert isinstance(operator, User)

    # Unauthenticated -> 401
    assert (
        client.post(f"/alerts/{alert_a.id}/assist", json={"note": "Need help"}).status_code
        == 401
    )
    assert client.get(f"/alerts/{alert_a.id}/assist").status_code == 401

    # Operator cannot submit assistance request -> 403
    assert (
        client.post(
            f"/alerts/{alert_a.id}/assist",
            headers=_auth(operator, settings),
            json={"note": "Operator test"},
        ).status_code
        == 403
    )

    # Zone B student cannot see Zone A alert -> 404 (no leak)
    assert (
        client.post(
            f"/alerts/{alert_a.id}/assist",
            headers=_auth(student_b, settings),
            json={"note": "Cross zone"},
        ).status_code
        == 404
    )

    # Resolved alert -> 409
    assert (
        client.post(
            f"/alerts/{alert_resolved.id}/assist",
            headers=_auth(student_a, settings),
            json={"note": "After resolved"},
        ).status_code
        == 409
    )

    # Students and staff cannot read operator list or mark handled -> 403
    assert (
        client.get(
            f"/alerts/{alert_a.id}/assist", headers=_auth(student_a, settings)
        ).status_code
        == 403
    )
    assert client.patch("/alerts/assist/1", headers=_auth(student_a, settings)).status_code == 403


def test_one_open_request_per_user_operator_responses_and_handle(
    client: TestClient,
    settings: Settings,
    session_factory,
    fixtures: dict[str, object],
) -> None:
    alert_a = fixtures["alert_a"]
    student_a = fixtures["student_a"]
    staff_a = fixtures["staff_a"]
    operator = fixtures["operator"]
    assert isinstance(alert_a, Alert)
    assert isinstance(student_a, User)
    assert isinstance(staff_a, User)
    assert isinstance(operator, User)

    first = client.post(
        f"/alerts/{alert_a.id}/assist",
        headers=_auth(student_a, settings),
        json={"note": "Stuck on 2nd floor"},
    )
    assert first.status_code == 201
    req_id = first.json()["id"]
    assert first.json()["status"] == "open"

    # Second open request by same user on same alert -> 409
    duplicate = client.post(
        f"/alerts/{alert_a.id}/assist",
        headers=_auth(student_a, settings),
        json={"note": "Sending again"},
    )
    assert duplicate.status_code == 409

    # Staff in same zone can also submit one
    second_user = client.post(
        f"/alerts/{alert_a.id}/assist",
        headers=_auth(staff_a, settings),
        json={"note": "Need wheelchair access"},
    )
    assert second_user.status_code == 201

    # Operator sees open_assistance_count and list in /responses and /assist
    resp_summary = client.get(
        f"/alerts/{alert_a.id}/responses", headers=_auth(operator, settings)
    )
    assert resp_summary.status_code == 200
    assert resp_summary.json()["open_assistance_count"] == 2
    assert len(resp_summary.json()["assistance_requests"]) == 2

    assist_list = client.get(
        f"/alerts/{alert_a.id}/assist", headers=_auth(operator, settings)
    )
    assert assist_list.status_code == 200
    assert len(assist_list.json()) == 2

    # Operator marks first handled; second handle returns 409
    handled = client.patch(
        f"/alerts/assist/{req_id}", headers=_auth(operator, settings)
    )
    assert handled.status_code == 200
    assert handled.json()["status"] == "handled"
    assert handled.json()["handled_at"] is not None

    assert (
        client.patch(
            f"/alerts/assist/{req_id}", headers=_auth(operator, settings)
        ).status_code
        == 409
    )

    resp_after = client.get(
        f"/alerts/{alert_a.id}/responses", headers=_auth(operator, settings)
    )
    assert resp_after.json()["open_assistance_count"] == 1

    # Once handled, the user may submit a fresh open request if needed
    reopened = client.post(
        f"/alerts/{alert_a.id}/assist",
        headers=_auth(student_a, settings),
        json={"note": "Follow-up request"},
    )
    assert reopened.status_code == 201

    with session_factory() as session:
        rows = (
            session.query(AssistanceRequest)
            .filter(AssistanceRequest.alert_id == alert_a.id)
            .all()
        )
        audits = (
            session.query(AuditLog)
            .filter(AuditLog.action.in_(["alert.assist_request", "alert.assist_handle"]))
            .all()
        )
    assert len(rows) == 3
    assert sum(1 for r in rows if r.status is AssistanceRequestStatus.OPEN) == 2
    assert len(audits) == 4


def test_assistance_note_over_300_chars_returns_422(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
) -> None:
    alert_a = fixtures["alert_a"]
    student_a = fixtures["student_a"]
    assert isinstance(alert_a, Alert)
    assert isinstance(student_a, User)

    resp = client.post(
        f"/alerts/{alert_a.id}/assist",
        headers=_auth(student_a, settings),
        json={"note": "x" * 301},
    )
    assert resp.status_code == 422
