"""Tests for alert fan-out counts, transaction safety, and alert lifecycle (AC-FAN-1, AC-FAN-2)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import (
    Alert,
    AuditLog,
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
from app.schemas import AlertCreate
from app.services import alerts as alerts_service
from app.services.notifications import InAppNotifier
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="alerts-flow-secret",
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
def campus_data(session_factory) -> dict[str, object]:
    with session_factory() as session:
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
        session.add_all([student_a1, student_a2, staff_a, student_b, inactive_a, operator])
        session.flush()

        approved_a = Incident(
            reporter_id=student_a1.id,
            type=IncidentType.FIRE,
            zone_id=zone_a.id,
            location_detail="2nd floor stairwell",
            description="Smoke reported in stairwell.",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        approved_b = Incident(
            reporter_id=student_b.id,
            type=IncidentType.POWER,
            zone_id=zone_b.id,
            location_detail="Main breaker",
            description="Power outage across campus.",
            suggested_severity=Severity.MEDIUM,
            status=IncidentStatus.APPROVED,
        )
        session.add_all([approved_a, approved_b])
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
            "approved_a": approved_a,
            "approved_b": approved_b,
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


def test_zone_alert_fans_out_only_to_active_zone_students_and_staff(
    client: TestClient,
    session_factory,
    campus_data: dict[str, object],
    settings: Settings,
) -> None:
    operator = campus_data["operator"]
    zone_a = campus_data["zone_a"]
    approved_a = campus_data["approved_a"]
    assert isinstance(operator, User)
    assert isinstance(zone_a, Zone)
    assert isinstance(approved_a, Incident)

    response = client.post(
        "/alerts",
        headers=_auth(operator, settings),
        json={
            "incident_id": approved_a.id,
            "severity": "high",
            "instructions": "Evacuate Hostel A via the north staircase.",
            "zone_id": zone_a.id,
            "campus_wide": False,
        },
    )

    assert response.status_code == 201
    alert_id = response.json()["id"]

    with session_factory() as session:
        deliveries = session.query(Delivery).filter_by(alert_id=alert_id).all()
        assert len(deliveries) == 3
        assert {d.user_id for d in deliveries} == {
            campus_data["student_a1"].id,  # type: ignore[attr-defined]
            campus_data["student_a2"].id,  # type: ignore[attr-defined]
            campus_data["staff_a"].id,  # type: ignore[attr-defined]
        }
        assert all(d.channel is DeliveryChannel.IN_APP for d in deliveries)
        assert all(d.status is DeliveryStatus.DELIVERED for d in deliveries)


def test_campus_wide_alert_fans_out_to_all_active_users(
    client: TestClient,
    session_factory,
    campus_data: dict[str, object],
    settings: Settings,
) -> None:
    operator = campus_data["operator"]
    approved_b = campus_data["approved_b"]
    assert isinstance(operator, User)
    assert isinstance(approved_b, Incident)

    response = client.post(
        "/alerts",
        headers=_auth(operator, settings),
        json={
            "incident_id": approved_b.id,
            "severity": "medium",
            "instructions": "Use emergency stairs while power is restored.",
            "campus_wide": True,
        },
    )

    assert response.status_code == 201
    alert_id = response.json()["id"]

    with session_factory() as session:
        deliveries = session.query(Delivery).filter_by(alert_id=alert_id).all()
        assert len(deliveries) == 5
        assert {d.user_id for d in deliveries} == {
            campus_data["student_a1"].id,  # type: ignore[attr-defined]
            campus_data["student_a2"].id,  # type: ignore[attr-defined]
            campus_data["staff_a"].id,  # type: ignore[attr-defined]
            campus_data["student_b"].id,  # type: ignore[attr-defined]
            operator.id,
        }


def test_fanout_failure_rolls_back_alert_and_deliveries(
    session_factory, campus_data: dict[str, object], monkeypatch: pytest.MonkeyPatch
) -> None:
    operator = campus_data["operator"]
    zone_a = campus_data["zone_a"]
    approved_a = campus_data["approved_a"]
    assert isinstance(operator, User)
    assert isinstance(zone_a, Zone)
    assert isinstance(approved_a, Incident)

    def _boom(*_args, **_kwargs):
        raise RuntimeError("Simulated fan-out failure")

    monkeypatch.setattr(alerts_service, "enqueue_deliveries", _boom)

    with session_factory() as session:
        with pytest.raises(RuntimeError, match="Simulated fan-out failure"):
            alerts_service.create_alert(
                session,
                operator,
                AlertCreate(
                    incident_id=approved_a.id,
                    severity=Severity.HIGH,
                    instructions="Evacuate immediately.",
                    zone_id=zone_a.id,
                    campus_wide=False,
                ),
            )

    with session_factory() as check_session:
        assert check_session.query(Alert).count() == 0
        assert check_session.query(Delivery).count() == 0
        assert check_session.query(AuditLog).filter_by(action="alert.create").count() == 0


def test_single_recipient_dispatch_failure_does_not_block_others_or_roll_back_alert(
    session_factory, campus_data: dict[str, object], settings: Settings
) -> None:
    operator = campus_data["operator"]
    zone_a = campus_data["zone_a"]
    approved_a = campus_data["approved_a"]
    failing_user = campus_data["student_a1"]
    assert isinstance(operator, User)
    assert isinstance(zone_a, Zone)
    assert isinstance(approved_a, Incident)
    assert isinstance(failing_user, User)

    def _flaky_transport(delivery: Delivery) -> None:
        if delivery.user_id == failing_user.id:
            raise ConnectionError("Simulated local socket error")

    with session_factory() as session:
        notifier = InAppNotifier(session, settings=settings, transport=_flaky_transport)
        alert = alerts_service.create_alert(
            session,
            operator,
            AlertCreate(
                incident_id=approved_a.id,
                severity=Severity.HIGH,
                instructions="Evacuate Hostel A.",
                zone_id=zone_a.id,
                campus_wide=False,
            ),
            notifier=notifier,
            settings=settings,
        )
        assert alert.id is not None

    with session_factory() as check_session:
        assert check_session.query(Alert).count() == 1
        deliveries = check_session.query(Delivery).order_by(Delivery.user_id).all()
        assert len(deliveries) == 3
        by_user = {d.user_id: d for d in deliveries}
        assert by_user[failing_user.id].status is DeliveryStatus.FAILED
        assert by_user[failing_user.id].attempt_count == 1
        assert by_user[failing_user.id].next_attempt_at is not None
        assert by_user[failing_user.id].last_error == "Simulated local socket error"
        assert by_user[campus_data["student_a2"].id].status is DeliveryStatus.DELIVERED  # type: ignore[attr-defined]
        assert by_user[campus_data["staff_a"].id].status is DeliveryStatus.DELIVERED  # type: ignore[attr-defined]


def test_list_active_alerts_enforces_zone_scope_and_hides_delivery_errors(
    client: TestClient,
    session_factory,
    campus_data: dict[str, object],
    settings: Settings,
) -> None:
    operator = campus_data["operator"]
    student_a1 = campus_data["student_a1"]
    student_b = campus_data["student_b"]
    zone_a = campus_data["zone_a"]
    approved_a = campus_data["approved_a"]
    approved_b = campus_data["approved_b"]
    assert isinstance(operator, User)
    assert isinstance(student_a1, User)
    assert isinstance(student_b, User)
    assert isinstance(zone_a, Zone)
    assert isinstance(approved_a, Incident)
    assert isinstance(approved_b, Incident)

    zone_alert_resp = client.post(
        "/alerts",
        headers=_auth(operator, settings),
        json={
            "incident_id": approved_a.id,
            "severity": "high",
            "instructions": "Evacuate Hostel A.",
            "zone_id": zone_a.id,
            "campus_wide": False,
        },
    )
    campus_alert_resp = client.post(
        "/alerts",
        headers=_auth(operator, settings),
        json={
            "incident_id": approved_b.id,
            "severity": "critical",
            "instructions": "Campus-wide power shutdown.",
            "campus_wide": True,
        },
    )
    assert zone_alert_resp.status_code == 201
    assert campus_alert_resp.status_code == 201
    zone_alert_id = zone_alert_resp.json()["id"]
    campus_alert_id = campus_alert_resp.json()["id"]

    # Student A sees zone A + campus-wide sorted by severity (critical first).
    list_a = client.get("/alerts/active", headers=_auth(student_a1, settings))
    assert list_a.status_code == 200
    items_a = list_a.json()
    assert [item["id"] for item in items_a] == [campus_alert_id, zone_alert_id]
    for item in items_a:
        assert {"type", "zone_id", "zone_name", "severity", "instructions", "created_at"} <= set(
            item
        )
        assert "last_error" not in item
        assert "reporter_name" not in item

    # Student B only sees campus-wide, never Zone A alert.
    list_b = client.get("/alerts/active", headers=_auth(student_b, settings))
    assert list_b.status_code == 200
    assert [item["id"] for item in list_b.json()] == [campus_alert_id]

    # Operator sees all active alerts.
    list_op = client.get("/alerts/active", headers=_auth(operator, settings))
    assert list_op.status_code == 200
    assert [item["id"] for item in list_op.json()] == [campus_alert_id, zone_alert_id]

    # After Student A acknowledges zone A alert, active list reflects acknowledged=True.
    ack_resp = client.post(
        f"/alerts/{zone_alert_id}/acknowledge",
        headers=_auth(student_a1, settings),
    )
    assert ack_resp.status_code == 200
    refreshed_a = client.get("/alerts/active", headers=_auth(student_a1, settings)).json()
    by_id = {item["id"]: item for item in refreshed_a}
    assert by_id[zone_alert_id]["acknowledged"] is True
    assert by_id[zone_alert_id]["acknowledged_at"] is not None
    assert by_id[campus_alert_id]["acknowledged"] is False


def test_operator_updates_and_resolve_block_further_acks_and_cancel_pending_deliveries(
    client: TestClient,
    session_factory,
    campus_data: dict[str, object],
    settings: Settings,
) -> None:
    operator = campus_data["operator"]
    student_a1 = campus_data["student_a1"]
    student_a2 = campus_data["student_a2"]
    zone_a = campus_data["zone_a"]
    approved_a = campus_data["approved_a"]
    assert isinstance(operator, User)
    assert isinstance(student_a1, User)
    assert isinstance(student_a2, User)
    assert isinstance(zone_a, Zone)
    assert isinstance(approved_a, Incident)

    created = client.post(
        "/alerts",
        headers=_auth(operator, settings),
        json={
            "incident_id": approved_a.id,
            "severity": "high",
            "instructions": "Evacuate Hostel A.",
            "zone_id": zone_a.id,
            "campus_wide": False,
        },
    )
    assert created.status_code == 201
    alert_id = created.json()["id"]

    # Non-operator cannot post update or change status.
    assert (
        client.post(
            f"/alerts/{alert_id}/updates",
            headers=_auth(student_a1, settings),
            json={"message": "Unauthorized update"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/alerts/{alert_id}/status",
            headers=_auth(student_a1, settings),
            json={"status": "resolved"},
        ).status_code
        == 403
    )

    update_resp = client.post(
        f"/alerts/{alert_id}/updates",
        headers=_auth(operator, settings),
        json={"message": "Fire crew arrived on site."},
    )
    assert update_resp.status_code == 201
    assert update_resp.json()["message"] == "Fire crew arrived on site."

    # Simulate one delivery still retrying when resolved.
    with session_factory() as session:
        pending_delivery = (
            session.query(Delivery)
            .filter_by(alert_id=alert_id, user_id=student_a2.id)
            .one()
        )
        pending_delivery.status = DeliveryStatus.FAILED
        session.commit()

    resolve_resp = client.patch(
        f"/alerts/{alert_id}/status",
        headers=_auth(operator, settings),
        json={"status": "resolved"},
    )
    assert resolve_resp.status_code == 200
    assert resolve_resp.json()["status"] == "resolved"

    # Resolved alerts disappear from active list and block acknowledgements with 409.
    assert client.get("/alerts/active", headers=_auth(student_a1, settings)).json() == []
    ack_after_resolve = client.post(
        f"/alerts/{alert_id}/acknowledge",
        headers=_auth(student_a1, settings),
    )
    assert ack_after_resolve.status_code == 409

    with session_factory() as session:
        cancelled_row = (
            session.query(Delivery)
            .filter_by(alert_id=alert_id, user_id=student_a2.id)
            .one()
        )
        assert cancelled_row.status is DeliveryStatus.CANCELLED
        assert (
            session.query(AuditLog)
            .filter_by(action="alert.update", entity="alert", entity_id=str(alert_id))
            .count()
            == 1
        )
        assert (
            session.query(AuditLog)
            .filter_by(action="alert.status_change", entity="alert", entity_id=str(alert_id))
            .count()
            == 1
        )
        assert (
            session.query(AuditLog)
            .filter_by(
                action="delivery.cancelled_on_resolve",
                entity="alert",
                entity_id=str(alert_id),
            )
            .count()
            == 1
        )
