"""User registration and role-assignment tests (G3, G6)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import AuditLog, Base, User, UserRole, Zone
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="users-test-secret",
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
def client(settings: Settings, session_factory) -> Iterator[TestClient]:
    app = create_app(settings=settings)

    def _override_db() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def seed_data(session_factory) -> dict[str, int]:
    with session_factory() as session:
        zone = Zone(name="Hostel A")
        session.add(zone)
        session.flush()

        student = User(
            name="Student One",
            email="student@example.test",
            role=UserRole.STUDENT,
            zone_id=zone.id,
            password_hash="x",
        )
        staff = User(
            name="Staff One",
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
        session.commit()
        return {
            "zone_id": zone.id,
            "student_id": student.id,
            "staff_id": staff.id,
            "operator_id": operator.id,
        }


def _headers(
    user_id: int, role: UserRole, zone_id: int | None, settings: Settings
) -> dict[str, str]:
    token = issue_token(
        User(
            id=user_id,
            name="Test",
            email="t@example.test",
            role=role,
            zone_id=zone_id,
            password_hash="x",
        ),
        settings=settings,
    )
    return {"Authorization": f"Bearer {token}"}


def test_staff_can_create_student_but_not_staff_or_operator(
    client: TestClient,
    settings: Settings,
    seed_data: dict[str, int],
) -> None:
    staff_headers = _headers(seed_data["staff_id"], UserRole.STAFF, seed_data["zone_id"], settings)

    created = client.post(
        "/users",
        json={
            "name": "New Student",
            "email": "new.student@example.test",
            "password": "password123",
            "role": "student",
            "zone_id": seed_data["zone_id"],
        },
        headers=staff_headers,
    )
    assert created.status_code == 201
    assert created.json()["role"] == "student"

    forbidden = client.post(
        "/users",
        json={
            "name": "Attempt Staff",
            "email": "attempt.staff@example.test",
            "password": "password123",
            "role": "staff",
            "zone_id": seed_data["zone_id"],
        },
        headers=staff_headers,
    )
    assert forbidden.status_code == 403


def test_operator_can_create_accounts_and_assign_staff_as_operator(
    client: TestClient,
    settings: Settings,
    session_factory,
    seed_data: dict[str, int],
) -> None:
    op_headers = _headers(seed_data["operator_id"], UserRole.OPERATOR, None, settings)

    staff_resp = client.post(
        "/users",
        json={
            "name": "New Staff",
            "email": "new.staff@example.test",
            "password": "password123",
            "role": "staff",
            "zone_id": seed_data["zone_id"],
        },
        headers=op_headers,
    )
    assert staff_resp.status_code == 201
    new_staff_id = staff_resp.json()["id"]

    promoted = client.patch(
        f"/users/{new_staff_id}/role",
        json={"role": "operator"},
        headers=op_headers,
    )
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "operator"
    assert promoted.json()["zone_id"] is None

    with session_factory() as session:
        logs = list(
            session.scalars(
                select(AuditLog).where(AuditLog.entity == "user").order_by(AuditLog.id.asc())
            )
        )
        assert [row.action for row in logs] == ["user.create", "user.role_update"]


def test_student_cannot_create_or_list_users_and_staff_cannot_assign_roles(
    client: TestClient,
    settings: Settings,
    seed_data: dict[str, int],
) -> None:
    stu_headers = _headers(
        seed_data["student_id"], UserRole.STUDENT, seed_data["zone_id"], settings
    )
    staff_headers = _headers(seed_data["staff_id"], UserRole.STAFF, seed_data["zone_id"], settings)

    assert client.get("/users", headers=stu_headers).status_code == 403
    assert (
        client.post(
            "/users",
            json={
                "name": "X",
                "email": "x@example.test",
                "password": "password123",
                "role": "student",
                "zone_id": seed_data["zone_id"],
            },
            headers=stu_headers,
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/users/{seed_data['staff_id']}/role",
            json={"role": "operator"},
            headers=staff_headers,
        ).status_code
        == 403
    )


def test_public_self_registration_defaults_to_student_and_operator_can_update_role(
    client: TestClient,
    settings: Settings,
    session_factory,
    seed_data: dict[str, int],
) -> None:
    zones_resp = client.get("/auth/zones")
    assert zones_resp.status_code == 200
    assert [z["id"] for z in zones_resp.json()] == [seed_data["zone_id"]]

    # Cannot smuggle a role field on self-registration (G3 / ADR-010)
    forged_role = client.post(
        "/auth/register",
        json={
            "name": "Forged",
            "email": "forged@example.test",
            "password": "password123",
            "zone_id": seed_data["zone_id"],
            "role": "operator",
        },
    )
    assert forged_role.status_code == 422

    # Valid registration creates student and returns an active session token
    registered = client.post(
        "/auth/register",
        json={
            "name": "Frontpage Student",
            "email": "frontpage@example.test",
            "password": "password123",
            "zone_id": seed_data["zone_id"],
        },
    )
    assert registered.status_code == 201
    body = registered.json()
    assert body["user"]["role"] == "student"
    assert body["user"]["zone_id"] == seed_data["zone_id"]
    assert body["access_token"]

    me = client.get("/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["role"] == "student"

    # Duplicate email returns 409
    duplicate = client.post(
        "/auth/register",
        json={
            "name": "Frontpage Student",
            "email": "frontpage@example.test",
            "password": "password123",
            "zone_id": seed_data["zone_id"],
        },
    )
    assert duplicate.status_code == 409

    # Operator can later change the student's role to staff or operator
    op_headers = _headers(seed_data["operator_id"], UserRole.OPERATOR, None, settings)
    promoted_staff = client.patch(
        f"/users/{body['user']['id']}/role",
        json={"role": "staff", "zone_id": seed_data["zone_id"]},
        headers=op_headers,
    )
    assert promoted_staff.status_code == 200
    assert promoted_staff.json()["role"] == "staff"

    with session_factory() as session:
        logs = list(
            session.scalars(
                select(AuditLog)
                .where(AuditLog.action.in_(["user.self_register", "user.role_update"]))
                .order_by(AuditLog.id.asc())
            )
        )
        assert [row.action for row in logs] == ["user.self_register", "user.role_update"]
