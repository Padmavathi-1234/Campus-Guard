from __future__ import annotations

from collections.abc import Iterator

import app.services.audit as audit
import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import AuditLog, Base, User, UserRole, Zone
from app.services.audit import record
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def session():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def actor(session: Session) -> User:
    zone = Zone(name="Hostel A")
    session.add(zone)
    session.flush()
    user = User(
        name="Operator One",
        email="operator@example.test",
        role=UserRole.OPERATOR,
        zone_id=zone.id,
        password_hash="not-a-real-hash",
    )
    session.add(user)
    session.commit()
    return user


def test_record_persists_every_field(session: Session, actor: User) -> None:
    record(
        session,
        action="incident.decision",
        actor_id=actor.id,
        entity="incident",
        entity_id=7,
        meta={"decision": "approved"},
    )
    session.commit()

    entry = session.query(AuditLog).one()
    assert entry.actor_id == actor.id
    assert entry.action == "incident.decision"
    assert entry.entity == "incident"
    assert entry.entity_id == "7"
    assert entry.meta_json == {"decision": "approved"}
    assert entry.created_at is not None


def test_record_defaults_meta_to_an_empty_dict(session: Session) -> None:
    record(session, action="auth.login_failed", actor_id=None, entity="user")
    session.commit()

    entry = session.query(AuditLog).one()
    assert entry.meta_json == {}
    assert entry.entity_id is None


def test_module_exposes_no_update_or_delete_function() -> None:
    forbidden = {"update", "delete", "edit", "remove", "purge"}

    assert forbidden.isdisjoint(dir(audit))


def test_get_db_yields_a_session_and_closes_it() -> None:
    dependency = get_db()

    session = next(dependency)
    assert isinstance(session, Session)
    dependency.close()


@pytest.fixture
def audit_api_env():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    settings = Settings(
        app_env="test",
        jwt_secret="audit-api-secret",
        database_url="sqlite://",
        _env_file=None,
    )
    with factory() as db:
        zone = Zone(name="Hostel A")
        db.add(zone)
        db.flush()
        student = User(
            name="Student A",
            email="student.audit@example.test",
            role=UserRole.STUDENT,
            zone_id=zone.id,
            password_hash="x",
        )
        staff = User(
            name="Staff A",
            email="staff.audit@example.test",
            role=UserRole.STAFF,
            zone_id=zone.id,
            password_hash="x",
        )
        operator = User(
            name="Operator Audit",
            email="operator.audit@example.test",
            role=UserRole.OPERATOR,
            zone_id=None,
            password_hash="x",
        )
        db.add_all([student, staff, operator])
        db.flush()
        record(db, action="auth.login", actor_id=student.id, entity="user", entity_id=student.id)
        record(
            db,
            action="incident.submit",
            actor_id=student.id,
            entity="incident",
            entity_id=1,
        )
        record(
            db,
            action="alert.create",
            actor_id=operator.id,
            entity="alert",
            entity_id=2,
        )
        record(
            db,
            action="alert.update",
            actor_id=operator.id,
            entity="alert",
            entity_id=2,
        )
        db.commit()
        users = {"student": student, "staff": staff, "operator": operator}

    app = create_app(settings)

    def _override_get_db() -> Iterator[Session]:
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client, settings, users
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_audit_route_rbac_filters_and_pagination(audit_api_env) -> None:
    client, settings, users = audit_api_env

    assert client.get("/audit").status_code == 401
    for non_op in ("student", "staff"):
        token = issue_token(users[non_op], settings=settings)
        assert (
            client.get("/audit", headers={"Authorization": f"Bearer {token}"}).status_code
            == 403
        )

    op_headers = {
        "Authorization": f"Bearer {issue_token(users['operator'], settings=settings)}"
    }

    all_rows = client.get("/audit", headers=op_headers)
    assert all_rows.status_code == 200
    assert len(all_rows.json()) == 4

    by_entity = client.get("/audit?entity=alert", headers=op_headers)
    assert by_entity.status_code == 200
    assert [row["action"] for row in by_entity.json()] == ["alert.update", "alert.create"]

    by_action = client.get("/audit?entity=alert&action=alert.create", headers=op_headers)
    assert by_action.status_code == 200
    assert len(by_action.json()) == 1
    assert by_action.json()[0]["entity_id"] == "2"

    paged = client.get("/audit?limit=2&offset=1", headers=op_headers)
    assert paged.status_code == 200
    assert len(paged.json()) == 2

    over_limit = client.get("/audit?limit=201", headers=op_headers)
    assert over_limit.status_code == 422
