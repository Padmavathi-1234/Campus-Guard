from __future__ import annotations

import app.services.audit as audit
import pytest
from app.db import get_db, make_engine
from app.models import AuditLog, Base, User, UserRole, Zone
from app.services.audit import record
from sqlalchemy.orm import Session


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
