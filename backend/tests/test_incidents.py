from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.models import (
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
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session, sessionmaker

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
FORBIDDEN_IMPORTS = {"alerts", "notifications", "acks"}


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="incidents-test-secret",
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
        closed = Zone(name="Old Annex", is_active=False)
        session.add_all([hostel, library, closed])
        session.flush()

        student_a = User(
            name="Student A",
            email="student.a@example.test",
            role=UserRole.STUDENT,
            zone_id=hostel.id,
            password_hash="x",
        )
        student_b = User(
            name="Student B",
            email="student.b@example.test",
            role=UserRole.STUDENT,
            zone_id=library.id,
            password_hash="x",
        )
        staff = User(
            name="Staff One",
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
        session.add_all([student_a, student_b, staff, operator])
        session.commit()
        return {
            "student_a": student_a,
            "student_b": student_b,
            "staff": staff,
            "operator": operator,
            "hostel_id": hostel.id,
            "library_id": library.id,
            "closed_id": closed.id,
        }


@pytest.fixture
def client(settings: Settings, session_factory, actors) -> Iterator[TestClient]:
    app_module = __import__("app.main", fromlist=["create_app"])
    app = app_module.create_app(settings)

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


def _payload(zone_id: int, **overrides) -> dict:
    body = {
        "type": "fire",
        "zone_id": zone_id,
        "location_detail": "North stairwell, 2nd floor",
        "description": "Smoke spotted near the electrical riser.",
        "suggested_severity": "high",
    }
    body.update(overrides)
    return body


def test_incidents_service_and_router_never_import_alert_modules() -> None:
    for relative_path in ("services/incidents.py", "routers/incidents.py"):
        source = (APP_ROOT / relative_path).read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.update(alias.name.split("."))
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported.update(node.module.split("."))
                for alias in node.names:
                    imported.add(alias.name)
        assert imported.isdisjoint(FORBIDDEN_IMPORTS), (
            f"{relative_path} imported forbidden modules: {imported & FORBIDDEN_IMPORTS}"
        )


def test_submit_creates_single_pending_incident_and_audit_row_with_zero_alerts(
    client: TestClient,
    settings: Settings,
    session_factory,
    actors: dict[str, object],
) -> None:
    student_a = actors["student_a"]
    hostel_id = actors["hostel_id"]
    assert isinstance(student_a, User)
    assert isinstance(hostel_id, int)

    response = client.post(
        "/incidents",
        json=_payload(hostel_id),
        headers=_auth(student_a, settings),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "pending"
    assert body["type"] == "fire"
    assert body["zone_id"] == hostel_id
    assert body["zone_name"] == "Hostel A"
    assert body["suggested_severity"] == "high"
    assert "reporter_id" not in body
    assert "reporter_name" not in body

    with session_factory() as session:
        assert session.query(Incident).count() == 1
        stored = session.query(Incident).one()
        assert stored.status is IncidentStatus.PENDING
        assert stored.reporter_id == student_a.id

        audit_rows = (
            session.query(AuditLog)
            .filter(AuditLog.action == "incident.submit")
            .all()
        )
        assert len(audit_rows) == 1
        assert audit_rows[0].actor_id == student_a.id
        assert audit_rows[0].entity == "incident"
        assert audit_rows[0].entity_id == str(stored.id)

        table_names = set(inspect(session.bind).get_table_names())
        for table in ("alerts", "deliveries"):
            if table in table_names:
                count = session.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()
                assert count == 0


def test_non_operator_cannot_submit_to_another_zone(
    client: TestClient,
    settings: Settings,
    session_factory,
    actors: dict[str, object],
) -> None:
    student_a = actors["student_a"]
    library_id = actors["library_id"]
    assert isinstance(student_a, User)
    assert isinstance(library_id, int)

    response = client.post(
        "/incidents",
        json=_payload(library_id),
        headers=_auth(student_a, settings),
    )

    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"
    with session_factory() as session:
        assert session.query(Incident).count() == 0


def test_operator_can_submit_to_any_active_zone_and_inactive_zone_is_404(
    client: TestClient,
    settings: Settings,
    actors: dict[str, object],
) -> None:
    operator = actors["operator"]
    library_id = actors["library_id"]
    closed_id = actors["closed_id"]
    assert isinstance(operator, User)
    assert isinstance(library_id, int)
    assert isinstance(closed_id, int)

    ok_resp = client.post(
        "/incidents",
        json=_payload(library_id),
        headers=_auth(operator, settings),
    )
    assert ok_resp.status_code == 201
    assert ok_resp.json()["status"] == "pending"

    closed_resp = client.post(
        "/incidents",
        json=_payload(closed_id),
        headers=_auth(operator, settings),
    )
    assert closed_resp.status_code == 404


def test_submit_rejects_unknown_field_overlength_and_invalid_enum(
    client: TestClient,
    settings: Settings,
    actors: dict[str, object],
) -> None:
    student_a = actors["student_a"]
    hostel_id = actors["hostel_id"]
    assert isinstance(student_a, User)
    assert isinstance(hostel_id, int)
    headers = _auth(student_a, settings)

    extra = client.post(
        "/incidents", json=_payload(hostel_id, status="approved"), headers=headers
    )
    assert extra.status_code == 422
    assert extra.json()["code"] == "validation_error"

    overlong = client.post(
        "/incidents",
        json=_payload(hostel_id, location_detail="x" * 201),
        headers=headers,
    )
    assert overlong.status_code == 422

    bad_enum = client.post(
        "/incidents",
        json=_payload(hostel_id, suggested_severity="urgent"),
        headers=headers,
    )
    assert bad_enum.status_code == 422


def test_mine_returns_only_callers_incidents_without_reporter_identity(
    client: TestClient,
    settings: Settings,
    actors: dict[str, object],
) -> None:
    student_a = actors["student_a"]
    student_b = actors["student_b"]
    hostel_id = actors["hostel_id"]
    library_id = actors["library_id"]
    assert isinstance(student_a, User)
    assert isinstance(student_b, User)
    assert isinstance(hostel_id, int)
    assert isinstance(library_id, int)

    a_resp = client.post(
        "/incidents", json=_payload(hostel_id), headers=_auth(student_a, settings)
    )
    b_resp = client.post(
        "/incidents",
        json=_payload(library_id, location_detail="Reading Hall"),
        headers=_auth(student_b, settings),
    )
    assert a_resp.status_code == 201
    assert b_resp.status_code == 201

    mine_a = client.get("/incidents/mine", headers=_auth(student_a, settings))
    assert mine_a.status_code == 200
    items = mine_a.json()
    assert len(items) == 1
    assert items[0]["id"] == a_resp.json()["id"]
    assert "reporter_id" not in items[0]
    assert "reporter_name" not in items[0]
    assert "reporter_role" not in items[0]


@pytest.mark.parametrize(
    ("actor_key", "expected_status"),
    [
        ("student_a", 403),
        ("staff", 403),
        ("operator", 200),
    ],
)
def test_operator_queue_rbac_matrix(
    client: TestClient,
    settings: Settings,
    actors: dict[str, object],
    actor_key: str,
    expected_status: int,
) -> None:
    user = actors[actor_key]
    assert isinstance(user, User)

    response = client.get("/incidents?status=pending", headers=_auth(user, settings))

    assert response.status_code == expected_status


def test_operator_queue_includes_reporter_name_and_filters_by_status(
    client: TestClient,
    settings: Settings,
    session_factory,
    actors: dict[str, object],
) -> None:
    student_a = actors["student_a"]
    operator = actors["operator"]
    hostel_id = actors["hostel_id"]
    assert isinstance(student_a, User)
    assert isinstance(operator, User)
    assert isinstance(hostel_id, int)

    pending_resp = client.post(
        "/incidents", json=_payload(hostel_id), headers=_auth(student_a, settings)
    )
    assert pending_resp.status_code == 201

    with session_factory() as session:
        session.add(
            Incident(
                reporter_id=student_a.id,
                type=IncidentType.POWER,
                zone_id=hostel_id,
                location_detail="Basement",
                description="Already reviewed item.",
                suggested_severity=Severity.LOW,
                status=IncidentStatus.APPROVED,
            )
        )
        session.commit()

    queue = client.get("/incidents?status=pending", headers=_auth(operator, settings))
    assert queue.status_code == 200
    items = queue.json()
    assert len(items) == 1
    assert items[0]["id"] == pending_resp.json()["id"]
    assert items[0]["reporter_name"] == "Student A"
    assert items[0]["reporter_role"] == "student"
    assert items[0]["zone_name"] == "Hostel A"


def test_get_incident_by_id_enforces_owner_or_operator_and_returns_404_otherwise(
    client: TestClient,
    settings: Settings,
    actors: dict[str, object],
) -> None:
    student_a = actors["student_a"]
    student_b = actors["student_b"]
    staff = actors["staff"]
    operator = actors["operator"]
    hostel_id = actors["hostel_id"]
    assert isinstance(student_a, User)
    assert isinstance(student_b, User)
    assert isinstance(staff, User)
    assert isinstance(operator, User)
    assert isinstance(hostel_id, int)

    created = client.post(
        "/incidents", json=_payload(hostel_id), headers=_auth(student_a, settings)
    )
    incident_id = created.json()["id"]

    owner_view = client.get(
        f"/incidents/{incident_id}", headers=_auth(student_a, settings)
    )
    assert owner_view.status_code == 200
    assert "reporter_name" not in owner_view.json()

    operator_view = client.get(
        f"/incidents/{incident_id}", headers=_auth(operator, settings)
    )
    assert operator_view.status_code == 200
    assert operator_view.json()["reporter_name"] == "Student A"
    assert operator_view.json()["reporter_role"] == "student"

    other_student = client.get(
        f"/incidents/{incident_id}", headers=_auth(student_b, settings)
    )
    assert other_student.status_code == 404

    other_staff = client.get(
        f"/incidents/{incident_id}", headers=_auth(staff, settings)
    )
    assert other_staff.status_code == 404

    missing = client.get("/incidents/999999", headers=_auth(operator, settings))
    assert missing.status_code == 404


def test_incident_endpoints_require_authentication(client: TestClient) -> None:
    assert client.post("/incidents", json=_payload(1)).status_code == 401
    assert client.get("/incidents/mine").status_code == 401
    assert client.get("/incidents?status=pending").status_code == 401
    assert client.get("/incidents/1").status_code == 401
