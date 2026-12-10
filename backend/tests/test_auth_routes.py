from __future__ import annotations

from collections.abc import Iterator

import jwt
import pytest
from app.auth import TOKEN_ALGORITHM, hash_password
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import AuditLog, Base, User, UserRole, Zone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

PASSWORD = "correct horse battery staple"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="login-test-secret",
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
def people(session_factory) -> dict[str, int]:
    with session_factory() as session:
        hostel = Zone(name="Hostel A")
        library = Zone(name="Library")
        closed = Zone(name="Old Block", is_active=False)
        session.add_all([hostel, library, closed])
        session.flush()

        student = User(
            name="Student One",
            email="student@example.test",
            role=UserRole.STUDENT,
            zone_id=hostel.id,
            password_hash=hash_password(PASSWORD),
        )
        inactive = User(
            name="Inactive Student",
            email="inactive@example.test",
            role=UserRole.STUDENT,
            zone_id=hostel.id,
            password_hash=hash_password(PASSWORD),
            is_active=False,
        )
        session.add_all([student, inactive])
        session.commit()
        return {
            "student_id": student.id,
            "hostel_id": hostel.id,
            "library_id": library.id,
            "closed_id": closed.id,
        }


@pytest.fixture
def client(settings: Settings, session_factory) -> Iterator[TestClient]:
    app = create_app(settings)

    @app.get("/boom")
    def boom() -> None:
        raise ZeroDivisionError("handler exploded")

    def _override_get_db() -> Iterator[Session]:
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def _count_audit(session_factory, action: str) -> int:
    with session_factory() as session:
        return session.query(AuditLog).filter(AuditLog.action == action).count()


def test_login_success_returns_token_and_user_without_hash(
    client: TestClient, settings: Settings, people: dict[str, int]
) -> None:
    response = client.post(
        "/auth/login",
        json={"email": "Student@Example.Test", "password": PASSWORD},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["id"] == people["student_id"]
    assert body["user"]["role"] == "student"
    assert "password_hash" not in body["user"]
    assert "password_hash" not in response.text

    claims = jwt.decode(
        body["access_token"], settings.jwt_secret, algorithms=[TOKEN_ALGORITHM]
    )
    assert claims["sub"] == str(people["student_id"])
    assert claims["role"] == "student"


def test_login_success_writes_an_audit_row(
    client: TestClient, session_factory, people: dict[str, int]
) -> None:
    client.post(
        "/auth/login", json={"email": "student@example.test", "password": PASSWORD}
    )

    with session_factory() as session:
        entry = session.query(AuditLog).filter(AuditLog.action == "auth.login").one()
    assert entry.actor_id == people["student_id"]
    assert entry.entity == "user"


def test_wrong_password_is_a_generic_401(
    client: TestClient, session_factory, people: dict[str, int]
) -> None:
    response = client.post(
        "/auth/login",
        json={"email": "student@example.test", "password": "not-the-password"},
    )

    assert response.status_code == 401
    assert response.json() == {
        "status": 401,
        "code": "unauthorized",
        "message": "Invalid email or password.",
    }
    assert _count_audit(session_factory, "auth.login_failed") == 1


def test_unknown_email_looks_the_same_as_a_wrong_password(
    client: TestClient, session_factory
) -> None:
    response = client.post(
        "/auth/login", json={"email": "nobody@example.test", "password": PASSWORD}
    )

    assert response.status_code == 401
    assert response.json()["message"] == "Invalid email or password."
    assert _count_audit(session_factory, "auth.login_failed") == 1


def test_audit_row_never_contains_the_password(
    client: TestClient, session_factory
) -> None:
    client.post(
        "/auth/login", json={"email": "student@example.test", "password": "wrong-pass"}
    )

    with session_factory() as session:
        entry = session.query(AuditLog).filter(AuditLog.action == "auth.login_failed").one()
    meta = entry.meta_json
    assert "wrong-pass" not in str(meta)
    assert "password" not in meta
    assert len(meta["email_sha256_32"]) == 32


def test_inactive_user_cannot_log_in(client: TestClient) -> None:
    response = client.post(
        "/auth/login", json={"email": "inactive@example.test", "password": PASSWORD}
    )

    assert response.status_code == 401
    assert response.json()["message"] == "Invalid email or password."


def test_me_requires_a_token(client: TestClient) -> None:
    response = client.get("/me")

    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"


def test_me_returns_the_current_user(client: TestClient, people: dict[str, int]) -> None:
    login = client.post(
        "/auth/login", json={"email": "student@example.test", "password": PASSWORD}
    )
    token = login.json()["access_token"]

    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json() == {
        "id": people["student_id"],
        "name": "Student One",
        "email": "student@example.test",
        "role": "student",
        "zone_id": people["hostel_id"],
    }


def test_zones_requires_a_token(client: TestClient) -> None:
    response = client.get("/zones")

    assert response.status_code == 401


def test_zones_lists_active_zones_for_an_authenticated_user(
    client: TestClient, people: dict[str, int]
) -> None:
    login = client.post(
        "/auth/login", json={"email": "student@example.test", "password": PASSWORD}
    )
    token = login.json()["access_token"]

    response = client.get("/zones", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    names = [zone["name"] for zone in response.json()]
    assert names == ["Hostel A", "Library"]
    assert people["closed_id"] not in [zone["id"] for zone in response.json()]


def test_unhandled_error_is_a_generic_500_without_a_traceback(
    client: TestClient,
) -> None:
    response = client.get("/boom")

    assert response.status_code == 500
    body = response.json()
    assert body == {
        "status": 500,
        "code": "internal_error",
        "message": "An unexpected error occurred.",
    }
    text = response.text.lower()
    assert "traceback" not in text
    assert "zerodivision" not in text
    assert "handler exploded" not in text
