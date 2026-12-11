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
    AuditLog,
    Base,
    Decision,
    DecisionOutcome,
    Incident,
    IncidentStatus,
    IncidentType,
    Severity,
    User,
    UserRole,
    Zone,
)
from app.schemas import AlertCreate, DecisionCreate
from app.services import alerts as alerts_service
from app.services import incidents as incidents_service
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="decision-test-secret",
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
def actors(session_factory) -> dict[str, object]:
    with session_factory() as session:
        hostel = Zone(name="Hostel A")
        library = Zone(name="Library")
        closed = Zone(name="Old Block", is_active=False)
        session.add_all([hostel, library, closed])
        session.flush()

        student = User(
            name="Student A",
            email="student@example.test",
            role=UserRole.STUDENT,
            zone_id=hostel.id,
            password_hash="x",
        )
        staff = User(
            name="Staff A",
            email="staff@example.test",
            role=UserRole.STAFF,
            zone_id=hostel.id,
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
            zone_id=hostel.id,
            location_detail="2nd floor electrical closet",
            description="Smoke visible near riser.",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.PENDING,
        )
        session.add(incident)
        session.commit()
        return {
            "student": student,
            "staff": staff,
            "operator": operator,
            "hostel_id": hostel.id,
            "library_id": library.id,
            "closed_id": closed.id,
            "incident_id": incident.id,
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
    ("role_key", "expected_status"),
    [
        ("student", 403),
        ("staff", 403),
        ("operator", 200),
    ],
)
def test_decision_endpoint_rbac_matrix(
    client: TestClient,
    settings: Settings,
    actors: dict[str, object],
    role_key: str,
    expected_status: int,
) -> None:
    user = actors[role_key]
    incident_id = actors["incident_id"]
    assert isinstance(user, User)
    assert isinstance(incident_id, int)

    response = client.post(
        f"/incidents/{incident_id}/decision",
        headers=_auth(user, settings),
        json={"decision": "approved", "note": "Verified."},
    )

    assert response.status_code == expected_status


def test_decision_endpoint_requires_authentication(
    client: TestClient, actors: dict[str, object]
) -> None:
    response = client.post(
        f"/incidents/{actors['incident_id']}/decision",
        json={"decision": "approved", "note": ""},
    )
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("outcome", "expected_incident_status"),
    [
        ("approved", IncidentStatus.APPROVED),
        ("rejected", IncidentStatus.REJECTED),
    ],
)
def test_operator_can_approve_or_reject_pending_incident_and_audit_is_written(
    client: TestClient,
    settings: Settings,
    session_factory,
    actors: dict[str, object],
    outcome: str,
    expected_incident_status: IncidentStatus,
) -> None:
    operator = actors["operator"]
    incident_id = actors["incident_id"]
    assert isinstance(operator, User)
    assert isinstance(incident_id, int)

    response = client.post(
        f"/incidents/{incident_id}/decision",
        headers=_auth(operator, settings),
        json={"decision": outcome, "note": f"Marked {outcome}."},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["incident_id"] == incident_id
    assert body["operator_id"] == operator.id
    assert body["decision"] == outcome
    assert body["note"] == f"Marked {outcome}."
    assert body["status"] == expected_incident_status.value

    with session_factory() as session:
        incident = session.get(Incident, incident_id)
        assert incident is not None
        assert incident.status is expected_incident_status
        decision_row = session.query(Decision).one()
        assert decision_row.decision is DecisionOutcome(outcome)
        audit_row = (
            session.query(AuditLog)
            .filter(AuditLog.action == "incident.decision")
            .one()
        )
        assert audit_row.actor_id == operator.id
        assert audit_row.entity == "incident"
        assert audit_row.entity_id == str(incident_id)


def test_deciding_twice_returns_409_without_extra_rows(
    client: TestClient,
    settings: Settings,
    session_factory,
    actors: dict[str, object],
) -> None:
    operator = actors["operator"]
    incident_id = actors["incident_id"]
    assert isinstance(operator, User)
    assert isinstance(incident_id, int)
    headers = _auth(operator, settings)

    first = client.post(
        f"/incidents/{incident_id}/decision",
        headers=headers,
        json={"decision": "approved", "note": "First decision."},
    )
    assert first.status_code == 200

    second = client.post(
        f"/incidents/{incident_id}/decision",
        headers=headers,
        json={"decision": "rejected", "note": "Second attempt."},
    )
    assert second.status_code == 409

    with session_factory() as session:
        assert session.query(Decision).count() == 1
        assert (
            session.query(AuditLog)
            .filter(AuditLog.action == "incident.decision")
            .count()
            == 1
        )


def test_decision_on_unknown_incident_returns_404(
    client: TestClient, settings: Settings, actors: dict[str, object]
) -> None:
    operator = actors["operator"]
    assert isinstance(operator, User)

    response = client.post(
        "/incidents/999999/decision",
        headers=_auth(operator, settings),
        json={"decision": "approved", "note": ""},
    )
    assert response.status_code == 404


def test_record_decision_service_enforces_operator_role(
    session_factory, actors: dict[str, object]
) -> None:
    student = actors["student"]
    incident_id = actors["incident_id"]
    assert isinstance(student, User)
    assert isinstance(incident_id, int)

    with session_factory() as session:
        with pytest.raises(HTTPException) as excinfo:
            incidents_service.record_decision(
                session,
                student,
                incident_id,
                DecisionCreate(decision=DecisionOutcome.APPROVED, note="Bypass attempt"),
            )
        assert excinfo.value.status_code == 403
        assert session.query(Decision).count() == 0


def _approve_incident(
    client: TestClient, settings: Settings, operator: User, incident_id: int
) -> None:
    response = client.post(
        f"/incidents/{incident_id}/decision",
        headers=_auth(operator, settings),
        json={"decision": "approved", "note": "Approved for alert."},
    )
    assert response.status_code == 200


@pytest.mark.parametrize(
    ("role_key", "expected_status"),
    [
        ("student", 403),
        ("staff", 403),
        ("operator", 201),
    ],
)
def test_create_alert_rbac_matrix(
    client: TestClient,
    settings: Settings,
    actors: dict[str, object],
    role_key: str,
    expected_status: int,
) -> None:
    operator = actors["operator"]
    user = actors[role_key]
    incident_id = actors["incident_id"]
    hostel_id = actors["hostel_id"]
    assert isinstance(operator, User)
    assert isinstance(user, User)
    assert isinstance(incident_id, int)
    assert isinstance(hostel_id, int)

    _approve_incident(client, settings, operator, incident_id)

    response = client.post(
        "/alerts",
        headers=_auth(user, settings),
        json={
            "incident_id": incident_id,
            "severity": "high",
            "instructions": "Evacuate via east stairs.",
            "zone_id": hostel_id,
            "campus_wide": False,
        },
    )
    assert response.status_code == expected_status


def test_create_alert_requires_authentication(
    client: TestClient, actors: dict[str, object]
) -> None:
    response = client.post(
        "/alerts",
        json={
            "incident_id": actors["incident_id"],
            "severity": "high",
            "instructions": "Test",
            "zone_id": actors["hostel_id"],
        },
    )
    assert response.status_code == 401


def test_create_alert_refuses_pending_rejected_and_duplicate_incidents(
    client: TestClient,
    settings: Settings,
    session_factory,
    actors: dict[str, object],
) -> None:
    operator = actors["operator"]
    student = actors["student"]
    incident_id = actors["incident_id"]
    hostel_id = actors["hostel_id"]
    assert isinstance(operator, User)
    assert isinstance(student, User)
    assert isinstance(incident_id, int)
    assert isinstance(hostel_id, int)
    headers = _auth(operator, settings)

    # Pending incident -> 409
    pending_resp = client.post(
        "/alerts",
        headers=headers,
        json={
            "incident_id": incident_id,
            "severity": "high",
            "instructions": "Should fail.",
            "zone_id": hostel_id,
        },
    )
    assert pending_resp.status_code == 409

    # Rejected incident -> 409
    reject_resp = client.post(
        f"/incidents/{incident_id}/decision",
        headers=headers,
        json={"decision": "rejected", "note": "False alarm."},
    )
    assert reject_resp.status_code == 200
    rejected_resp = client.post(
        "/alerts",
        headers=headers,
        json={
            "incident_id": incident_id,
            "severity": "high",
            "instructions": "Should fail.",
            "zone_id": hostel_id,
        },
    )
    assert rejected_resp.status_code == 409

    # Duplicate incident -> 409
    with session_factory() as session:
        dup_incident = Incident(
            reporter_id=student.id,
            type=IncidentType.POWER,
            zone_id=hostel_id,
            location_detail="Main gate",
            description="Duplicate power report.",
            suggested_severity=Severity.LOW,
            status=IncidentStatus.DUPLICATE,
        )
        session.add(dup_incident)
        session.commit()
        dup_id = dup_incident.id

    dup_resp = client.post(
        "/alerts",
        headers=headers,
        json={
            "incident_id": dup_id,
            "severity": "low",
            "instructions": "Should fail.",
            "zone_id": hostel_id,
        },
    )
    assert dup_resp.status_code == 409

    with session_factory() as session:
        assert session.query(Alert).count() == 0


def test_create_alert_from_approved_incident_copies_type_and_audits(
    client: TestClient,
    settings: Settings,
    session_factory,
    actors: dict[str, object],
) -> None:
    operator = actors["operator"]
    incident_id = actors["incident_id"]
    library_id = actors["library_id"]
    assert isinstance(operator, User)
    assert isinstance(incident_id, int)
    assert isinstance(library_id, int)

    _approve_incident(client, settings, operator, incident_id)

    response = client.post(
        "/alerts",
        headers=_auth(operator, settings),
        json={
            "incident_id": incident_id,
            "severity": "critical",
            "instructions": "Avoid the wing immediately.",
            "zone_id": library_id,
            "campus_wide": False,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["incident_id"] == incident_id
    assert body["type"] == "fire"
    assert body["severity"] == "critical"
    assert body["zone_id"] == library_id
    assert body["zone_name"] == "Library"
    assert body["status"] == "active"

    # Second alert for same approved incident is refused (409).
    second = client.post(
        "/alerts",
        headers=_auth(operator, settings),
        json={
            "incident_id": incident_id,
            "severity": "low",
            "instructions": "Duplicate alert.",
            "zone_id": library_id,
        },
    )
    assert second.status_code == 409

    with session_factory() as session:
        assert session.query(Alert).count() == 1
        stored = session.query(Alert).one()
        assert stored.status is AlertStatus.ACTIVE
        audit_row = (
            session.query(AuditLog)
            .filter(AuditLog.action == "alert.create")
            .one()
        )
        assert audit_row.actor_id == operator.id
        assert audit_row.entity == "alert"
        assert audit_row.entity_id == str(stored.id)


def test_create_campus_wide_alert_stores_null_zone_and_validates_zone_and_severity(
    client: TestClient,
    settings: Settings,
    actors: dict[str, object],
) -> None:
    operator = actors["operator"]
    incident_id = actors["incident_id"]
    closed_id = actors["closed_id"]
    assert isinstance(operator, User)
    assert isinstance(incident_id, int)
    assert isinstance(closed_id, int)
    headers = _auth(operator, settings)

    _approve_incident(client, settings, operator, incident_id)

    bad_severity = client.post(
        "/alerts",
        headers=headers,
        json={
            "incident_id": incident_id,
            "severity": "extreme",
            "instructions": "Invalid severity.",
            "campus_wide": True,
        },
    )
    assert bad_severity.status_code == 422

    bad_zone = client.post(
        "/alerts",
        headers=headers,
        json={
            "incident_id": incident_id,
            "severity": "high",
            "instructions": "Inactive zone.",
            "zone_id": closed_id,
            "campus_wide": False,
        },
    )
    assert bad_zone.status_code == 422

    campus_wide = client.post(
        "/alerts",
        headers=headers,
        json={
            "incident_id": incident_id,
            "severity": "high",
            "instructions": "Campus-wide precautionary alert.",
            "campus_wide": True,
        },
    )
    assert campus_wide.status_code == 201
    assert campus_wide.json()["zone_id"] is None
    assert campus_wide.json()["zone_name"] is None


def test_create_alert_service_enforces_operator_role(
    session_factory, actors: dict[str, object]
) -> None:
    student = actors["student"]
    incident_id = actors["incident_id"]
    hostel_id = actors["hostel_id"]
    assert isinstance(student, User)
    assert isinstance(incident_id, int)
    assert isinstance(hostel_id, int)

    with session_factory() as session:
        incident = session.get(Incident, incident_id)
        assert incident is not None
        incident.status = IncidentStatus.APPROVED
        session.commit()

        with pytest.raises(HTTPException) as excinfo:
            alerts_service.create_alert(
                session,
                student,
                AlertCreate(
                    incident_id=incident_id,
                    severity=Severity.HIGH,
                    instructions="Bypass attempt.",
                    zone_id=hostel_id,
                ),
            )
        assert excinfo.value.status_code == 403
        assert session.query(Alert).count() == 0
