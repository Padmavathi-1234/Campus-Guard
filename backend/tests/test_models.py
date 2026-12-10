from __future__ import annotations

import pytest
from app.models import AuditLog, Base, User, UserRole, Zone
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session


@pytest.fixture
def engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record):  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as session:
        yield session


def _zone(name: str = "Hostel A") -> Zone:
    return Zone(name=name)


def _user(**overrides) -> User:
    values = {
        "name": "Test Student",
        "email": "student@example.test",
        "role": UserRole.STUDENT,
        "zone_id": None,
        "password_hash": "not-a-real-hash",
        "is_active": True,
    }
    values.update(overrides)
    return User(**values)


def test_zone_name_is_unique(session: Session) -> None:
    session.add(_zone())
    session.commit()

    session.add(_zone())
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_user_email_is_unique(session: Session) -> None:
    session.add(_user())
    session.commit()

    session.add(_user(name="Someone Else"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_user_role_stores_the_enum_value(session: Session) -> None:
    session.add(_user(role=UserRole.OPERATOR))
    session.commit()

    stored = session.query(User).one()
    assert stored.role is UserRole.OPERATOR


def test_user_role_rejects_an_unknown_value(session: Session) -> None:
    session.add(_user(role="admin"))

    with pytest.raises(StatementError) as excinfo:
        session.commit()

    assert "not among the defined enum values" in str(excinfo.value)
    session.rollback()


def test_user_zone_foreign_key_is_enforced(session: Session) -> None:
    session.add(_user(zone_id=999))

    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_user_can_be_campus_wide_without_a_zone(session: Session) -> None:
    session.add(_user(role=UserRole.OPERATOR, zone_id=None))
    session.commit()

    assert session.query(User).one().zone_id is None


def test_audit_actor_is_nullable_for_system_events(session: Session) -> None:
    session.add(
        AuditLog(
            actor_id=None,
            action="seed.completed",
            entity="system",
            entity_id=None,
            meta_json={"zones": 6},
        )
    )
    session.commit()

    entry = session.query(AuditLog).one()
    assert entry.actor_id is None
    assert entry.meta_json == {"zones": 6}
    assert entry.created_at is not None


def test_audit_actor_foreign_key_is_enforced(session: Session) -> None:
    session.add(
        AuditLog(actor_id=12345, action="test", entity="user", meta_json={})
    )

    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()
