"""Tests for NotificationPort, recipient resolution, InAppNotifier, and channel stubs (G4, G7)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from app.config import Settings
from app.models import (
    Alert,
    Base,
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
from app.services.notifications import (
    InAppNotifier,
    NotificationPort,
    enqueue_deliveries,
    resolve_recipients,
)
from app.services.ports_stubs import EmailNotifier, PushNotifier, SMSNotifier
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session


@pytest.fixture
def session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record):  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def campus_fixtures(session: Session) -> dict[str, object]:
    zone_a = Zone(name="Hostel A")
    zone_b = Zone(name="Library")
    session.add_all([zone_a, zone_b])
    session.flush()

    student_a1 = User(
        name="Student A1",
        email="student.a1@example.test",
        role=UserRole.STUDENT,
        zone_id=zone_a.id,
        password_hash="x",
    )
    student_a2 = User(
        name="Student A2",
        email="student.a2@example.test",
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
    inactive_a = User(
        name="Inactive A",
        email="inactive.a@example.test",
        role=UserRole.STUDENT,
        zone_id=zone_a.id,
        password_hash="x",
        is_active=False,
    )
    operator = User(
        name="Operator One",
        email="operator@example.test",
        role=UserRole.OPERATOR,
        zone_id=None,
        password_hash="x",
    )
    operator_in_zone_a = User(
        name="Operator Zoned",
        email="operator.a@example.test",
        role=UserRole.OPERATOR,
        zone_id=zone_a.id,
        password_hash="x",
    )
    session.add_all(
        [
            student_a1,
            student_a2,
            staff_a,
            student_b,
            inactive_a,
            operator,
            operator_in_zone_a,
        ]
    )
    session.flush()

    incident_zone = Incident(
        reporter_id=student_a1.id,
        type=IncidentType.FIRE,
        zone_id=zone_a.id,
        location_detail="Block A hallway",
        description="Smoke alarm active.",
        suggested_severity=Severity.HIGH,
        status=IncidentStatus.APPROVED,
    )
    incident_campus = Incident(
        reporter_id=student_b.id,
        type=IncidentType.POWER,
        zone_id=zone_b.id,
        location_detail="Main substation",
        description="Campus-wide power outage.",
        suggested_severity=Severity.MEDIUM,
        status=IncidentStatus.APPROVED,
    )
    session.add_all([incident_zone, incident_campus])
    session.flush()

    zone_alert = Alert(
        incident_id=incident_zone.id,
        type=IncidentType.FIRE,
        severity=Severity.HIGH,
        instructions="Exit Hostel A immediately.",
        zone_id=zone_a.id,
        created_by=operator.id,
    )
    campus_alert = Alert(
        incident_id=incident_campus.id,
        type=IncidentType.POWER,
        severity=Severity.MEDIUM,
        instructions="Avoid lifts across campus.",
        zone_id=None,
        created_by=operator.id,
    )
    session.add_all([zone_alert, campus_alert])
    session.commit()
    return {
        "zone_a": zone_a,
        "zone_b": zone_b,
        "student_a1": student_a1,
        "student_a2": student_a2,
        "staff_a": staff_a,
        "student_b": student_b,
        "inactive_a": inactive_a,
        "operator": operator,
        "operator_in_zone_a": operator_in_zone_a,
        "zone_alert": zone_alert,
        "campus_alert": campus_alert,
    }


def test_resolve_recipients_for_zone_alert_excludes_operators_other_zones_and_inactive(
    session: Session, campus_fixtures: dict[str, object]
) -> None:
    zone_alert = campus_fixtures["zone_alert"]
    assert isinstance(zone_alert, Alert)

    recipients = resolve_recipients(session, zone_alert)
    recipient_ids = {user.id for user in recipients}

    assert recipient_ids == {
        campus_fixtures["student_a1"].id,  # type: ignore[attr-defined]
        campus_fixtures["student_a2"].id,  # type: ignore[attr-defined]
        campus_fixtures["staff_a"].id,  # type: ignore[attr-defined]
    }


def test_resolve_recipients_for_campus_wide_alert_includes_all_active_roles(
    session: Session, campus_fixtures: dict[str, object]
) -> None:
    campus_alert = campus_fixtures["campus_alert"]
    assert isinstance(campus_alert, Alert)

    recipients = resolve_recipients(session, campus_alert)
    recipient_ids = {user.id for user in recipients}

    assert recipient_ids == {
        campus_fixtures["student_a1"].id,  # type: ignore[attr-defined]
        campus_fixtures["student_a2"].id,  # type: ignore[attr-defined]
        campus_fixtures["staff_a"].id,  # type: ignore[attr-defined]
        campus_fixtures["student_b"].id,  # type: ignore[attr-defined]
        campus_fixtures["operator"].id,  # type: ignore[attr-defined]
        campus_fixtures["operator_in_zone_a"].id,  # type: ignore[attr-defined]
    }


def test_in_app_notifier_writes_delivered_rows_and_is_idempotent(
    session: Session, campus_fixtures: dict[str, object]
) -> None:
    zone_alert = campus_fixtures["zone_alert"]
    assert isinstance(zone_alert, Alert)
    recipients = resolve_recipients(session, zone_alert)

    notifier = InAppNotifier(
        session,
        settings=Settings(app_env="test", jwt_secret="ports-test-secret", _env_file=None),
    )
    assert isinstance(notifier, NotificationPort)

    first = notifier.send(zone_alert, recipients)
    session.commit()
    assert len(first) == 3
    assert all(row.channel is DeliveryChannel.IN_APP for row in first)
    assert all(row.status is DeliveryStatus.DELIVERED for row in first)
    assert all(row.attempt_count == 1 for row in first)
    assert all(row.delivered_at is not None for row in first)

    second = notifier.send(zone_alert, recipients)
    session.commit()
    assert len(second) == 3
    assert session.query(Delivery).filter_by(alert_id=zone_alert.id).count() == 3


def test_enqueue_deliveries_handles_duplicate_recipient_idempotently(
    session: Session, campus_fixtures: dict[str, object]
) -> None:
    zone_alert = campus_fixtures["zone_alert"]
    student_a1 = campus_fixtures["student_a1"]
    assert isinstance(zone_alert, Alert)
    assert isinstance(student_a1, User)

    created = enqueue_deliveries(session, zone_alert, [student_a1, student_a1])
    session.commit()
    assert len(created) == 1
    assert created[0].status is DeliveryStatus.PENDING

    again = enqueue_deliveries(session, zone_alert, [student_a1])
    session.commit()
    assert len(again) == 1
    assert again[0].id == created[0].id
    assert session.query(Delivery).count() == 1


@pytest.mark.parametrize("stub_cls", [SMSNotifier, EmailNotifier, PushNotifier])
def test_non_in_app_channel_stubs_raise_not_implemented_and_write_no_rows(
    session: Session,
    campus_fixtures: dict[str, object],
    stub_cls: type[NotificationPort],
) -> None:
    zone_alert = campus_fixtures["zone_alert"]
    student_a1 = campus_fixtures["student_a1"]
    assert isinstance(zone_alert, Alert)
    assert isinstance(student_a1, User)

    stub = stub_cls()
    assert isinstance(stub, NotificationPort)

    with pytest.raises(NotImplementedError, match="Not implemented in MVP \\(G7\\)"):
        stub.send(zone_alert, [student_a1])

    assert session.query(Delivery).count() == 0
    assert [member.value for member in DeliveryChannel] == ["in_app"]


def test_backend_app_imports_no_provider_or_aws_sdk() -> None:
    forbidden = {
        "twilio",
        "sendgrid",
        "firebase_admin",
        "pywebpush",
        "onesignal",
        "boto3",
        "botocore",
        "aioboto3",
    }
    app_root = Path(__file__).resolve().parents[1] / "app"
    for py_file in app_root.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden, (
                        f"Forbidden SDK import {alias.name} in {py_file}"
                    )
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in forbidden, (
                    f"Forbidden SDK import {node.module} in {py_file}"
                )
