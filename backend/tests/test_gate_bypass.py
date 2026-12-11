"""Gate-bypass enumeration test (AC-GATE-3, G2, G3).

Every route in the application that writes an ``Alert`` (or ``Delivery`` in P4) is
enumerated in ``ALERT_OR_DELIVERY_WRITE_ROUTES`` so later phases extend this single
list and prove no endpoint can bypass the human approval gate.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import (
    Alert,
    Base,
    Incident,
    IncidentStatus,
    IncidentType,
    Severity,
    User,
    UserRole,
    Zone,
)
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

ALERT_OR_DELIVERY_WRITE_ROUTES: list[tuple[str, str]] = [
    ("POST", "/alerts"),
]

KNOWN_NON_ALERT_WRITE_ROUTES: set[tuple[str, str]] = {
    ("POST", "/auth/login"),
    ("POST", "/auth/register"),
    ("POST", "/users"),
    ("PATCH", "/users/{user_id}/role"),
    ("POST", "/incidents"),
    ("POST", "/incidents/{incident_id}/decision"),
    ("POST", "/incidents/{incident_id}/duplicate"),
    ("POST", "/alerts/{alert_id}/acknowledge"),
    ("POST", "/alerts/{alert_id}/assist"),
    ("PATCH", "/alerts/assist/{request_id}"),
    ("POST", "/alerts/{alert_id}/updates"),
    ("PATCH", "/alerts/{alert_id}/status"),
    ("POST", "/dead-letters/{dead_letter_id}/redrive"),
    ("POST", "/safety-updates"),
}

MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="gate-bypass-secret",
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

        incidents: dict[str, Incident] = {}
        for status in (
            IncidentStatus.PENDING,
            IncidentStatus.REJECTED,
            IncidentStatus.DUPLICATE,
            IncidentStatus.APPROVED,
        ):
            incident = Incident(
                reporter_id=student.id,
                type=IncidentType.FIRE,
                zone_id=zone.id,
                location_detail="Corridor A",
                description=f"Incident in state {status.value}",
                suggested_severity=Severity.HIGH,
                status=status,
            )
            session.add(incident)
            incidents[status.value] = incident
        session.commit()
        return {
            "zone_id": zone.id,
            "student": student,
            "staff": staff,
            "operator": operator,
            "incidents": incidents,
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


def test_every_mutating_route_is_accounted_for(settings: Settings) -> None:
    app = create_app(settings)
    discovered: set[tuple[str, str]] = set()
    for route in app.routes:
        if isinstance(route, APIRoute):
            for method in route.methods & MUTATING_METHODS:
                discovered.add((method, route.path))

    enumerated = set(ALERT_OR_DELIVERY_WRITE_ROUTES) | KNOWN_NON_ALERT_WRITE_ROUTES
    assert discovered == enumerated, (
        "Update ALERT_OR_DELIVERY_WRITE_ROUTES or KNOWN_NON_ALERT_WRITE_ROUTES "
        f"for routes: {discovered ^ enumerated}"
    )


@pytest.mark.parametrize(("method", "path"), ALERT_OR_DELIVERY_WRITE_ROUTES)
def test_alert_write_routes_refuse_non_operators_and_non_approved_incidents(
    client: TestClient,
    settings: Settings,
    session_factory,
    fixtures: dict[str, object],
    method: str,
    path: str,
) -> None:
    zone_id = fixtures["zone_id"]
    student = fixtures["student"]
    staff = fixtures["staff"]
    operator = fixtures["operator"]
    incidents = fixtures["incidents"]
    assert isinstance(zone_id, int)
    assert isinstance(student, User)
    assert isinstance(staff, User)
    assert isinstance(operator, User)
    assert isinstance(incidents, dict)

    approved_payload = {
        "incident_id": incidents["approved"].id,
        "severity": "high",
        "instructions": "Evacuate immediately.",
        "zone_id": zone_id,
        "campus_wide": False,
    }

    unauth = client.request(method, path, json=approved_payload)
    assert unauth.status_code == 401

    for non_operator in (student, staff):
        resp = client.request(
            method, path, headers=_auth(non_operator, settings), json=approved_payload
        )
        assert resp.status_code == 403

    for bad_status in ("pending", "rejected", "duplicate"):
        bad_payload = {**approved_payload, "incident_id": incidents[bad_status].id}
        resp = client.request(
            method, path, headers=_auth(operator, settings), json=bad_payload
        )
        assert resp.status_code == 409

    with session_factory() as session:
        assert session.query(Alert).count() == 0


def test_incident_intake_and_decision_never_create_alerts(
    client: TestClient,
    settings: Settings,
    session_factory,
    fixtures: dict[str, object],
) -> None:
    zone_id = fixtures["zone_id"]
    student = fixtures["student"]
    operator = fixtures["operator"]
    assert isinstance(zone_id, int)
    assert isinstance(student, User)
    assert isinstance(operator, User)

    bad_submit = client.post(
        "/incidents",
        headers=_auth(student, settings),
        json={
            "type": "fire",
            "zone_id": zone_id,
            "location_detail": "Stairwell",
            "description": "Trying to bypass status.",
            "suggested_severity": "high",
            "status": "approved",
        },
    )
    assert bad_submit.status_code == 422

    submitted = client.post(
        "/incidents",
        headers=_auth(student, settings),
        json={
            "type": "fire",
            "zone_id": zone_id,
            "location_detail": "Stairwell",
            "description": "Smoke detected.",
            "suggested_severity": "high",
        },
    )
    assert submitted.status_code == 201
    incident_id = submitted.json()["id"]

    decided = client.post(
        f"/incidents/{incident_id}/decision",
        headers=_auth(operator, settings),
        json={"decision": "approved", "note": "Approved."},
    )
    assert decided.status_code == 200

    with session_factory() as session:
        assert session.query(Alert).count() == 0


def test_dlq_routes_never_bypass_gate_or_allow_non_operators(
    client: TestClient,
    settings: Settings,
    session_factory,
    fixtures: dict[str, object],
) -> None:
    student = fixtures["student"]
    staff = fixtures["staff"]
    operator = fixtures["operator"]
    assert isinstance(student, User)
    assert isinstance(staff, User)
    assert isinstance(operator, User)

    assert client.get("/dead-letters").status_code == 401
    assert client.post("/dead-letters/1/redrive").status_code == 401

    for non_operator in (student, staff):
        dlq_list = client.get("/dead-letters", headers=_auth(non_operator, settings))
        assert dlq_list.status_code == 403
        dlq_redrive = client.post(
            "/dead-letters/1/redrive",
            headers=_auth(non_operator, settings),
        )
        assert dlq_redrive.status_code == 403

    op_missing = client.post("/dead-letters/1/redrive", headers=_auth(operator, settings))
    assert op_missing.status_code == 404

    with session_factory() as session:
        assert session.query(Alert).count() == 0
