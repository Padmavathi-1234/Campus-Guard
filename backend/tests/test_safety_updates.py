"""Tests for P6 #51 voluntary safety updates (AC-STR-4, G3, G4, G6)."""

from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import AuditLog, Base, SafetyUpdate, User, UserRole, Zone
from app.schemas import SafetyUpdateCreate
from app.services.safety_updates import publish_safety_update
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="safety-updates-test-secret",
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
        closed = Zone(name="Old Annex", is_active=False)
        session.add_all([zone_a, zone_b, closed])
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
        session.commit()
        return {
            "zone_a": zone_a.id,
            "zone_b": zone_b.id,
            "closed_zone": closed.id,
            "student_a": student_a,
            "staff_a": staff_a,
            "student_b": student_b,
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


def test_unauthenticated_requests_return_401(client: TestClient) -> None:
    assert client.get("/safety-updates").status_code == 401
    assert (
        client.post(
            "/safety-updates",
            json={"title": "Check exits", "body": "Keep exits clear.", "campus_wide": True},
        ).status_code
        == 401
    )


@pytest.mark.parametrize("role_key", ["student_a", "staff_a"])
def test_non_operators_cannot_publish_safety_updates(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
    role_key: str,
) -> None:
    user = fixtures[role_key]
    assert isinstance(user, User)

    response = client.post(
        "/safety-updates",
        headers=_auth(user, settings),
        json={"title": "Advisory", "body": "Stay hydrated.", "campus_wide": True},
    )

    assert response.status_code == 403


def test_service_enforces_operator_role_directly(
    session_factory, fixtures: dict[str, object]
) -> None:
    student = fixtures["student_a"]
    assert isinstance(student, User)
    payload = SafetyUpdateCreate(title="Advisory", body="Walk in groups.", campus_wide=True)

    with session_factory() as session:
        with pytest.raises(HTTPException) as excinfo:
            publish_safety_update(session, student, payload)

    assert excinfo.value.status_code == 403


def test_operator_publishes_zone_and_campus_wide_updates_with_audit(
    client: TestClient,
    settings: Settings,
    session_factory,
    fixtures: dict[str, object],
) -> None:
    operator = fixtures["operator"]
    zone_a_id = fixtures["zone_a"]
    assert isinstance(operator, User)

    zone_resp = client.post(
        "/safety-updates",
        headers=_auth(operator, settings),
        json={
            "title": "Water maintenance in Hostel A",
            "body": "Drinking water supply resumes at 18:00.",
            "zone_id": zone_a_id,
        },
    )
    campus_resp = client.post(
        "/safety-updates",
        headers=_auth(operator, settings),
        json={
            "title": "Evening lighting notice",
            "body": "Use lit walkways after 19:00.",
            "campus_wide": True,
        },
    )

    assert zone_resp.status_code == 201
    assert zone_resp.json()["zone_id"] == zone_a_id
    assert zone_resp.json()["zone_name"] == "Hostel A"
    assert zone_resp.json()["campus_wide"] is False

    assert campus_resp.status_code == 201
    assert campus_resp.json()["zone_id"] is None
    assert campus_resp.json()["campus_wide"] is True

    with session_factory() as session:
        updates = session.query(SafetyUpdate).all()
        audits = (
            session.query(AuditLog)
            .filter(AuditLog.action == "safety_update.publish")
            .all()
        )

    assert len(updates) == 2
    assert len(audits) == 2
    assert all(entry.actor_id == operator.id for entry in audits)
    assert all(entry.entity == "safety_update" for entry in audits)


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "   ", "body": "Valid body", "campus_wide": True},
        {"title": "Valid", "body": "   ", "campus_wide": True},
        {"title": "x" * 121, "body": "Valid body", "campus_wide": True},
        {"title": "Valid", "body": "x" * 1001, "campus_wide": True},
        {"title": "Valid", "body": "Valid body"},
        {"title": "Valid", "body": "Valid body", "zone_id": 1, "campus_wide": True},
        {"title": "Valid", "body": "Valid body", "campus_wide": True, "extra": "nope"},
    ],
)
def test_validation_rejects_invalid_payloads_with_422(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
    payload: dict[str, object],
) -> None:
    operator = fixtures["operator"]
    assert isinstance(operator, User)

    response = client.post(
        "/safety-updates",
        headers=_auth(operator, settings),
        json=payload,
    )

    assert response.status_code == 422


def test_unknown_or_inactive_zone_returns_422(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
) -> None:
    operator = fixtures["operator"]
    assert isinstance(operator, User)

    missing = client.post(
        "/safety-updates",
        headers=_auth(operator, settings),
        json={"title": "Notice", "body": "Check area.", "zone_id": 9999},
    )
    inactive = client.post(
        "/safety-updates",
        headers=_auth(operator, settings),
        json={
            "title": "Notice",
            "body": "Check area.",
            "zone_id": fixtures["closed_zone"],
        },
    )

    assert missing.status_code == 422
    assert inactive.status_code == 422


def test_zone_scoping_on_list_safety_updates(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
) -> None:
    operator = fixtures["operator"]
    student_a = fixtures["student_a"]
    staff_a = fixtures["staff_a"]
    student_b = fixtures["student_b"]
    zone_a_id = fixtures["zone_a"]
    zone_b_id = fixtures["zone_b"]
    assert isinstance(operator, User)
    assert isinstance(student_a, User)
    assert isinstance(staff_a, User)
    assert isinstance(student_b, User)

    client.post(
        "/safety-updates",
        headers=_auth(operator, settings),
        json={"title": "Zone A update", "body": "Body A", "zone_id": zone_a_id},
    )
    client.post(
        "/safety-updates",
        headers=_auth(operator, settings),
        json={"title": "Zone B update", "body": "Body B", "zone_id": zone_b_id},
    )
    client.post(
        "/safety-updates",
        headers=_auth(operator, settings),
        json={"title": "Campus update", "body": "Body All", "campus_wide": True},
    )

    list_a = client.get("/safety-updates", headers=_auth(student_a, settings))
    list_staff_a = client.get("/safety-updates", headers=_auth(staff_a, settings))
    list_b = client.get("/safety-updates", headers=_auth(student_b, settings))
    list_ops = client.get("/safety-updates", headers=_auth(operator, settings))
    filtered_ops = client.get(
        f"/safety-updates?zone_id={zone_b_id}", headers=_auth(operator, settings)
    )
    cross_zone = client.get(
        f"/safety-updates?zone_id={zone_b_id}", headers=_auth(student_a, settings)
    )
    staff_cross_zone = client.get(
        f"/safety-updates?zone_id={zone_b_id}", headers=_auth(staff_a, settings)
    )

    assert list_a.status_code == 200
    assert {item["title"] for item in list_a.json()} == {"Zone A update", "Campus update"}

    assert list_staff_a.status_code == 200
    assert {item["title"] for item in list_staff_a.json()} == {"Zone A update", "Campus update"}

    assert list_b.status_code == 200
    assert {item["title"] for item in list_b.json()} == {"Zone B update", "Campus update"}

    assert list_ops.status_code == 200
    assert len(list_ops.json()) == 3

    assert filtered_ops.status_code == 200
    assert [item["title"] for item in filtered_ops.json()] == ["Zone B update"]

    assert cross_zone.status_code == 403
    assert staff_cross_zone.status_code == 403


def test_safety_updates_service_does_not_import_incidents_alerts_or_notifications() -> None:
    service_path = (
        Path(__file__).resolve().parents[1] / "app" / "services" / "safety_updates.py"
    )
    tree = ast.parse(service_path.read_text(encoding="utf-8"))
    forbidden_fragments = ("incidents", "alerts", "notifications", "acks")

    imported_names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imported_names.append(module)
            imported_names.extend(f"{module}.{alias.name}" for alias in node.names)

    for name in imported_names:
        for fragment in forbidden_fragments:
            assert fragment not in name, f"Forbidden import {name!r} in safety_updates.py"
