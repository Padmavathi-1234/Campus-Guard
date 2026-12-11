"""Tests for operator response summary endpoint and counts (AC-OPS-1, AC-DLQ-4)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import (
    Acknowledgement,
    Alert,
    AlertUpdate,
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
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret="responses-test-secret",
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
def fixtures(session_factory) -> dict[str, object]:
    with session_factory() as session:
        zone = Zone(name="Hostel A")
        session.add(zone)
        session.flush()

        users = []
        for idx in range(5):
            user = User(
                name=f"Student {idx}",
                email=f"student{idx}@example.test",
                role=UserRole.STUDENT,
                zone_id=zone.id,
                password_hash="x",
            )
            users.append(user)
        staff = User(
            name="Staff A",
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
        session.add_all([*users, staff, operator])
        session.flush()

        incident = Incident(
            reporter_id=users[0].id,
            type=IncidentType.FIRE,
            zone_id=zone.id,
            location_detail="Hallway",
            description="Alarm triggered.",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        session.add(incident)
        session.flush()

        alert = Alert(
            incident_id=incident.id,
            type=IncidentType.FIRE,
            severity=Severity.HIGH,
            instructions="Exit immediately.",
            zone_id=zone.id,
            created_by=operator.id,
        )
        session.add(alert)
        session.flush()

        statuses = [
            DeliveryStatus.DELIVERED,
            DeliveryStatus.DELIVERED,
            DeliveryStatus.FAILED,
            DeliveryStatus.DEAD,
            DeliveryStatus.PENDING,
            DeliveryStatus.CANCELLED,
        ]
        for user, status in zip([*users, staff], statuses, strict=True):
            err = (
                "Transport failed"
                if status in {DeliveryStatus.FAILED, DeliveryStatus.DEAD}
                else None
            )
            session.add(
                Delivery(
                    alert_id=alert.id,
                    user_id=user.id,
                    channel=DeliveryChannel.IN_APP,
                    status=status,
                    last_error=err,
                )
            )
        session.add_all(
            [
                Acknowledgement(alert_id=alert.id, user_id=users[0].id),
                Acknowledgement(alert_id=alert.id, user_id=users[1].id),
                AlertUpdate(
                    alert_id=alert.id,
                    message="Security team is checking floor 2.",
                    created_by=operator.id,
                ),
            ]
        )
        session.commit()
        return {
            "student": users[0],
            "staff": staff,
            "operator": operator,
            "alert": alert,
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


@pytest.mark.parametrize(
    ("actor_key", "expected_status"),
    [("student", 403), ("staff", 403), ("operator", 200)],
)
def test_responses_rbac_matrix(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
    actor_key: str,
    expected_status: int,
) -> None:
    alert = fixtures["alert"]
    actor = fixtures[actor_key]
    assert isinstance(alert, Alert)
    assert isinstance(actor, User)

    assert client.get(f"/alerts/{alert.id}/responses").status_code == 401
    resp = client.get(f"/alerts/{alert.id}/responses", headers=_auth(actor, settings))
    assert resp.status_code == expected_status


def test_responses_returns_exact_delivery_and_ack_counts_and_updates(
    client: TestClient,
    settings: Settings,
    fixtures: dict[str, object],
) -> None:
    alert = fixtures["alert"]
    operator = fixtures["operator"]
    assert isinstance(alert, Alert)
    assert isinstance(operator, User)

    resp = client.get(f"/alerts/{alert.id}/responses", headers=_auth(operator, settings))
    assert resp.status_code == 200
    body = resp.json()
    assert body["alert_id"] == alert.id
    assert body["acknowledgement_count"] == 2
    assert body["total_deliveries"] == 6
    assert body["delivery_counts"] == {
        "pending": 1,
        "delivered": 2,
        "failed": 1,
        "dead": 1,
        "cancelled": 1,
    }
    assert len(body["updates"]) == 1
    assert body["updates"][0]["message"] == "Security team is checking floor 2."

    missing = client.get("/alerts/999999/responses", headers=_auth(operator, settings))
    assert missing.status_code == 404
