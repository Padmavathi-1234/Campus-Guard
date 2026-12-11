from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.models import (
    Acknowledgement,
    Alert,
    AlertStatus,
    AlertUpdate,
    AuditLog,
    Base,
    DeadLetter,
    Decision,
    DecisionOutcome,
    Delivery,
    DeliveryChannel,
    DeliveryStatus,
    Incident,
    IncidentStatus,
    IncidentType,
    Severity,
    User,
    UserRole,
    Zone,
)
from sqlalchemy import create_engine, event, inspect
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


def test_incident_defaults_to_pending_and_stores_enums(session: Session) -> None:
    zone = _zone()
    session.add(zone)
    session.flush()
    user = _user(zone_id=zone.id)
    session.add(user)
    session.flush()

    incident = Incident(
        reporter_id=user.id,
        type=IncidentType.FIRE,
        zone_id=zone.id,
        location_detail="Second floor corridor",
        description="Smoke coming from electrical panel.",
        suggested_severity=Severity.HIGH,
    )
    session.add(incident)
    session.commit()

    stored = session.query(Incident).one()
    assert stored.status is IncidentStatus.PENDING
    assert stored.type is IncidentType.FIRE
    assert stored.suggested_severity is Severity.HIGH
    assert stored.duplicate_of_id is None
    assert stored.created_at is not None
    assert stored.updated_at is not None


def test_incident_rejects_unknown_type_and_missing_foreign_keys(session: Session) -> None:
    session.add(
        Incident(
            reporter_id=999,
            type="earthquake",
            zone_id=999,
            location_detail="Lab",
            description="Test",
            suggested_severity=Severity.LOW,
        )
    )

    with pytest.raises(StatementError):
        session.commit()
    session.rollback()


def _seed_incident(session: Session) -> tuple[Zone, User, User, Incident]:
    zone = _zone()
    session.add(zone)
    session.flush()
    reporter = _user(email="reporter@example.test", zone_id=zone.id)
    operator = _user(email="operator@example.test", role=UserRole.OPERATOR, zone_id=None)
    session.add_all([reporter, operator])
    session.flush()
    incident = Incident(
        reporter_id=reporter.id,
        type=IncidentType.FIRE,
        zone_id=zone.id,
        location_detail="Block B lobby",
        description="Alarm panel triggered.",
        suggested_severity=Severity.HIGH,
    )
    session.add(incident)
    session.flush()
    return zone, reporter, operator, incident


def test_decision_incident_id_is_unique_and_enum_validated(session: Session) -> None:
    _, _, operator, incident = _seed_incident(session)

    session.add(
        Decision(
            incident_id=incident.id,
            operator_id=operator.id,
            decision=DecisionOutcome.APPROVED,
            note="Confirmed by guard.",
        )
    )
    session.commit()

    stored = session.query(Decision).one()
    assert stored.decision is DecisionOutcome.APPROVED
    assert stored.note == "Confirmed by guard."

    session.add(
        Decision(
            incident_id=incident.id,
            operator_id=operator.id,
            decision=DecisionOutcome.REJECTED,
            note="Duplicate attempt.",
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    session.add(
        Decision(
            incident_id=incident.id,
            operator_id=operator.id,
            decision="escalated",
            note="",
        )
    )
    with pytest.raises(StatementError):
        session.commit()
    session.rollback()


def test_alert_incident_id_is_unique_and_supports_campus_wide_null_zone(
    session: Session,
) -> None:
    _, _, operator, incident = _seed_incident(session)

    alert = Alert(
        incident_id=incident.id,
        type=IncidentType.FIRE,
        severity=Severity.CRITICAL,
        instructions="Evacuate via nearest stairs.",
        zone_id=None,
        created_by=operator.id,
    )
    session.add(alert)
    session.commit()

    stored = session.query(Alert).one()
    assert stored.status is AlertStatus.ACTIVE
    assert stored.zone_id is None
    assert stored.type is IncidentType.FIRE
    assert stored.severity is Severity.CRITICAL

    session.add(
        Alert(
            incident_id=incident.id,
            type=IncidentType.FIRE,
            severity=Severity.HIGH,
            instructions="Second alert for same incident.",
            zone_id=None,
            created_by=operator.id,
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_alembic_upgrade_and_downgrade_through_decisions_alerts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    backend_root = Path(__file__).resolve().parents[1]
    db_file = tmp_path / "migration_0004.db"
    db_url = f"sqlite:///{db_file}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("JWT_SECRET", "migration-test-secret")

    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_root / "alembic"))

    command.upgrade(cfg, "head")
    engine = create_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert {"zones", "users", "audit_logs", "incidents", "decisions", "alerts"} <= tables
    finally:
        engine.dispose()

    command.downgrade(cfg, "base")
    engine = create_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert tables == {"alembic_version"}
    finally:
        engine.dispose()

    command.upgrade(cfg, "head")


def _seed_alert(session: Session) -> tuple[Zone, User, User, Incident, Alert]:
    zone, reporter, operator, incident = _seed_incident(session)
    alert = Alert(
        incident_id=incident.id,
        type=incident.type,
        severity=Severity.HIGH,
        instructions="Proceed to the nearest open courtyard.",
        zone_id=zone.id,
        created_by=operator.id,
    )
    session.add(alert)
    session.flush()
    return zone, reporter, operator, incident, alert


def test_delivery_unique_per_alert_user_channel_and_enum_guarded(session: Session) -> None:
    _, reporter, _, _, alert = _seed_alert(session)

    delivery = Delivery(
        alert_id=alert.id,
        user_id=reporter.id,
        channel=DeliveryChannel.IN_APP,
        status=DeliveryStatus.PENDING,
    )
    session.add(delivery)
    session.commit()

    stored = session.query(Delivery).one()
    assert stored.channel is DeliveryChannel.IN_APP
    assert stored.status is DeliveryStatus.PENDING
    assert stored.attempt_count == 0
    assert stored.last_error is None
    assert stored.next_attempt_at is None
    assert stored.delivered_at is None

    session.add(
        Delivery(
            alert_id=alert.id,
            user_id=reporter.id,
            channel=DeliveryChannel.IN_APP,
            status=DeliveryStatus.DELIVERED,
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    session.add(
        Delivery(
            alert_id=alert.id,
            user_id=reporter.id,
            channel="sms",
            status=DeliveryStatus.PENDING,
        )
    )
    with pytest.raises(StatementError):
        session.commit()
    session.rollback()

    session.add(
        Delivery(
            alert_id=alert.id,
            user_id=reporter.id,
            channel=DeliveryChannel.IN_APP,
            status="unknown_status",
        )
    )
    with pytest.raises(StatementError):
        session.commit()
    session.rollback()


def test_acknowledgement_is_unique_per_alert_and_user(session: Session) -> None:
    _, reporter, _, _, alert = _seed_alert(session)

    ack = Acknowledgement(alert_id=alert.id, user_id=reporter.id)
    session.add(ack)
    session.commit()

    stored = session.query(Acknowledgement).one()
    assert stored.alert_id == alert.id
    assert stored.user_id == reporter.id
    assert stored.created_at is not None

    session.add(Acknowledgement(alert_id=alert.id, user_id=reporter.id))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_alert_update_and_dead_letter_constraints(session: Session) -> None:
    _, reporter, operator, _, alert = _seed_alert(session)

    update = AlertUpdate(
        alert_id=alert.id,
        message="All clear on the first floor; stairwells remain open.",
        created_by=operator.id,
    )
    delivery = Delivery(
        alert_id=alert.id,
        user_id=reporter.id,
        channel=DeliveryChannel.IN_APP,
        status=DeliveryStatus.DEAD,
        attempt_count=3,
        last_error="Simulated timeout",
    )
    session.add_all([update, delivery])
    session.flush()

    dead_letter = DeadLetter(
        delivery_id=delivery.id,
        alert_id=alert.id,
        user_id=reporter.id,
        channel=DeliveryChannel.IN_APP,
        final_error="Simulated timeout",
        attempt_count=3,
    )
    session.add(dead_letter)
    session.commit()

    stored_update = session.query(AlertUpdate).one()
    assert stored_update.message.startswith("All clear")
    assert stored_update.created_at is not None

    stored_dlq = session.query(DeadLetter).one()
    assert stored_dlq.delivery_id == delivery.id
    assert stored_dlq.redriven_at is None
    assert stored_dlq.attempt_count == 3

    session.add(
        DeadLetter(
            delivery_id=delivery.id,
            alert_id=alert.id,
            user_id=reporter.id,
            channel=DeliveryChannel.IN_APP,
            final_error="Duplicate dead letter",
            attempt_count=3,
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_alembic_upgrade_and_downgrade_through_deliveries_acks_updates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    backend_root = Path(__file__).resolve().parents[1]
    db_file = tmp_path / "migration_0005.db"
    db_url = f"sqlite:///{db_file}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("JWT_SECRET", "migration-test-secret")

    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_root / "alembic"))

    command.upgrade(cfg, "head")
    engine = create_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert {
            "zones",
            "users",
            "audit_logs",
            "incidents",
            "decisions",
            "alerts",
            "deliveries",
            "acknowledgements",
            "alert_updates",
            "dead_letters",
        } <= tables
    finally:
        engine.dispose()

    command.downgrade(cfg, "base")
    engine = create_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert tables == {"alembic_version"}
    finally:
        engine.dispose()

    command.upgrade(cfg, "head")
