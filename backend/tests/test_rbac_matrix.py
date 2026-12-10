from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.auth import issue_token
from app.db import get_db, make_engine
from app.models import Base, User, UserRole, Zone
from app.rbac import current_user, require_roles, scope_zone
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture(autouse=True)
def _environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("JWT_SECRET", "rbac-test-secret")


@pytest.fixture
def session_factory():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def users(session_factory) -> dict[str, User]:
    with session_factory() as session:
        zone = Zone(name="Hostel A")
        other_zone = Zone(name="Library")
        session.add_all([zone, other_zone])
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
        inactive = User(
            name="Inactive Student",
            email="inactive@example.test",
            role=UserRole.STUDENT,
            zone_id=zone.id,
            password_hash="x",
            is_active=False,
        )
        session.add_all([student, staff, operator, inactive])
        session.commit()
        result = {
            "student": student,
            "staff": staff,
            "operator": operator,
            "inactive": inactive,
            "zone_id": zone.id,
            "other_zone_id": other_zone.id,
        }
    return result


@pytest.fixture
def client(session_factory, users) -> Iterator[TestClient]:
    from app.config import Settings
    from app.main import create_app

    app = create_app(Settings(app_env="test", jwt_secret="rbac-test-secret", _env_file=None))
    reporter_required = require_roles(UserRole.STUDENT, UserRole.STAFF)
    operator_required = require_roles(UserRole.OPERATOR)

    @app.get("/reporter-only")
    def reporter_only(user: User = Depends(reporter_required)):
        return {"id": user.id, "role": user.role.value}

    @app.get("/operator-only")
    def operator_only(user: User = Depends(operator_required)):
        return {"id": user.id, "role": user.role.value}

    @app.get("/me")
    def me(user: User = Depends(current_user)):
        return {
            "id": user.id,
            "role": user.role.value,
            "zone_id": user.zone_id,
        }

    @app.get("/scope")
    def scope(zone_id: int | None = None, user: User = Depends(current_user)):
        return {"zone_id": scope_zone(user, zone_id)}

    def _override_get_db() -> Iterator[Session]:
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {issue_token(user)}"}


def test_missing_token_is_401(client: TestClient) -> None:
    response = client.get("/me")

    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"


def test_invalid_token_is_401(client: TestClient) -> None:
    response = client.get("/me", headers={"Authorization": "Bearer not-a-token"})

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("role", "reporter_status", "operator_status"),
    [
        ("student", 200, 403),
        ("staff", 200, 403),
        ("operator", 403, 200),
    ],
)
def test_role_matrix(
    client: TestClient,
    users: dict[str, User],
    role: str,
    reporter_status: int,
    operator_status: int,
) -> None:
    headers = _auth(users[role])

    assert client.get("/reporter-only", headers=headers).status_code == reporter_status
    assert client.get("/operator-only", headers=headers).status_code == operator_status


def test_deactivated_user_is_401_even_with_a_valid_token(
    client: TestClient, users: dict[str, User]
) -> None:
    response = client.get("/me", headers=_auth(users["inactive"]))

    assert response.status_code == 401


def test_forged_role_claim_is_ignored(
    client: TestClient, users: dict[str, User]
) -> None:
    token = issue_token(users["student"])
    # Re-sign a token that claims operator; the database still says student.
    import jwt
    from app.auth import TOKEN_ALGORITHM
    from app.config import Settings

    claims = jwt.decode(token, Settings().jwt_secret, algorithms=[TOKEN_ALGORITHM])
    claims["role"] = "operator"
    forged = jwt.encode(claims, Settings().jwt_secret, algorithm=TOKEN_ALGORITHM)

    response = client.get(
        "/operator-only", headers={"Authorization": f"Bearer {forged}"}
    )

    assert response.status_code == 403


def test_forged_zone_claim_is_ignored(
    client: TestClient, users: dict[str, User]
) -> None:
    import jwt
    from app.auth import TOKEN_ALGORITHM
    from app.config import Settings

    token = issue_token(users["student"])
    claims = jwt.decode(token, Settings().jwt_secret, algorithms=[TOKEN_ALGORITHM])
    claims["zone_id"] = users["other_zone_id"]
    forged = jwt.encode(claims, Settings().jwt_secret, algorithm=TOKEN_ALGORITHM)

    response = client.get("/scope", headers={"Authorization": f"Bearer {forged}"})

    assert response.status_code == 200
    assert response.json()["zone_id"] == users["zone_id"]


def test_non_operator_cannot_scope_to_another_zone(
    client: TestClient, users: dict[str, User]
) -> None:
    response = client.get(
        f"/scope?zone_id={users['other_zone_id']}", headers=_auth(users["student"])
    )

    assert response.status_code == 403


def test_operator_may_scope_to_any_zone_or_all(
    client: TestClient, users: dict[str, User]
) -> None:
    headers = _auth(users["operator"])

    other = client.get(f"/scope?zone_id={users['other_zone_id']}", headers=headers)
    everything = client.get("/scope", headers=headers)

    assert other.json()["zone_id"] == users["other_zone_id"]
    assert everything.json()["zone_id"] is None


def test_non_operator_without_a_requested_zone_gets_their_own(
    client: TestClient, users: dict[str, User]
) -> None:
    response = client.get("/scope", headers=_auth(users["student"]))

    assert response.status_code == 200
    assert response.json()["zone_id"] == users["zone_id"]
