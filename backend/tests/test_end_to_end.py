"""End-to-end core workflow API test (AC-CORE-1, P4-T12)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.auth import hash_password
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import Alert, Base, Delivery, User, UserRole, Zone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def e2e_env():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    settings = Settings(
        app_env="test",
        jwt_secret="e2e-test-secret",
        database_url="sqlite://",
        _env_file=None,
    )
    pw_hash = hash_password("CampusGuard123!")

    with factory() as session:
        zone_a = Zone(name="Hostel A")
        zone_b = Zone(name="Library")
        session.add_all([zone_a, zone_b])
        session.flush()

        users = [
            User(
                name="Student A1",
                email="student.a1@example.test",
                role=UserRole.STUDENT,
                zone_id=zone_a.id,
                password_hash=pw_hash,
            ),
            User(
                name="Student A2",
                email="student.a2@example.test",
                role=UserRole.STUDENT,
                zone_id=zone_a.id,
                password_hash=pw_hash,
            ),
            User(
                name="Staff A",
                email="staff.a@example.test",
                role=UserRole.STAFF,
                zone_id=zone_a.id,
                password_hash=pw_hash,
            ),
            User(
                name="Student B",
                email="student.b@example.test",
                role=UserRole.STUDENT,
                zone_id=zone_b.id,
                password_hash=pw_hash,
            ),
            User(
                name="Operator One",
                email="operator@example.test",
                role=UserRole.OPERATOR,
                zone_id=None,
                password_hash=pw_hash,
            ),
        ]
        session.add_all(users)
        session.commit()
        ids = {"zone_a": zone_a.id, "zone_b": zone_b.id}

    app = create_app(settings)

    def _override_get_db() -> Iterator[Session]:
        session = factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client, factory, ids
    Base.metadata.drop_all(engine)
    engine.dispose()


def _login(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post(
        "/auth/login",
        json={"email": email, "password": "CampusGuard123!"},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_full_core_workflow_end_to_end_via_api(e2e_env) -> None:
    client, factory, ids = e2e_env

    student_a1 = _login(client, "student.a1@example.test")
    student_a2 = _login(client, "student.a2@example.test")
    staff_a = _login(client, "staff.a@example.test")
    student_b = _login(client, "student.b@example.test")
    operator = _login(client, "operator@example.test")

    # 1. Submit two pending incidents (zero alerts or deliveries created: G1).
    rep1 = client.post(
        "/incidents",
        headers=student_a1,
        json={
            "type": "other",
            "zone_id": ids["zone_a"],
            "location_detail": "North lawn",
            "description": "False alarm test submission.",
            "suggested_severity": "low",
        },
    )
    rep2 = client.post(
        "/incidents",
        headers=staff_a,
        json={
            "type": "fire",
            "zone_id": ids["zone_a"],
            "location_detail": "2nd floor stairwell",
            "description": "Smoke visible near electrical panel.",
            "suggested_severity": "high",
        },
    )
    assert rep1.status_code == 201
    assert rep2.status_code == 201
    assert rep1.json()["status"] == "pending"
    assert rep2.json()["status"] == "pending"

    with factory() as session:
        assert session.query(Alert).count() == 0
        assert session.query(Delivery).count() == 0

    # 2. Operator reviews queue: rejects rep1, approves rep2.
    queue = client.get("/incidents?status=pending", headers=operator)
    assert queue.status_code == 200
    assert {item["id"] for item in queue.json()} == {rep1.json()["id"], rep2.json()["id"]}

    reject_resp = client.post(
        f"/incidents/{rep1.json()['id']}/decision",
        headers=operator,
        json={"decision": "rejected", "note": "Unverified duplicate noise."},
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "rejected"

    # Rejected incident cannot produce an alert (G2).
    blocked_alert = client.post(
        "/alerts",
        headers=operator,
        json={
            "incident_id": rep1.json()["id"],
            "severity": "low",
            "instructions": "Should be refused.",
            "zone_id": ids["zone_a"],
            "campus_wide": False,
        },
    )
    assert blocked_alert.status_code == 409

    approve_resp = client.post(
        f"/incidents/{rep2.json()['id']}/decision",
        headers=operator,
        json={"decision": "approved", "note": "Guard verified smoke on floor 2."},
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "approved"

    # 3. Operator creates Zone A alert from approved incident.
    alert_resp = client.post(
        "/alerts",
        headers=operator,
        json={
            "incident_id": rep2.json()["id"],
            "severity": "high",
            "instructions": "Evacuate Hostel A via the east stairs.",
            "zone_id": ids["zone_a"],
            "campus_wide": False,
        },
    )
    assert alert_resp.status_code == 201
    alert_id = alert_resp.json()["id"]

    # 4. Zone A student sees it; Zone B student cannot see or acknowledge it (G4).
    active_a1 = client.get("/alerts/active", headers=student_a1)
    assert active_a1.status_code == 200
    assert [a["id"] for a in active_a1.json()] == [alert_id]

    active_b = client.get("/alerts/active", headers=student_b)
    assert active_b.status_code == 200
    assert active_b.json() == []
    assert (
        client.post(f"/alerts/{alert_id}/acknowledge", headers=student_b).status_code == 404
    )

    # 5. Two Zone A acknowledgements (one repeated idempotently).
    ack1 = client.post(f"/alerts/{alert_id}/acknowledge", headers=student_a1)
    ack1_repeat = client.post(f"/alerts/{alert_id}/acknowledge", headers=student_a1)
    ack2 = client.post(f"/alerts/{alert_id}/acknowledge", headers=staff_a)
    assert ack1.status_code == 200
    assert ack1_repeat.status_code == 200
    assert ack1_repeat.json()["id"] == ack1.json()["id"]
    assert ack2.status_code == 200

    # 6. Operator posts update and checks response summary counts.
    update = client.post(
        f"/alerts/{alert_id}/updates",
        headers=operator,
        json={"message": "Electrical panel isolated; all clear pending inspection."},
    )
    assert update.status_code == 201

    responses = client.get(f"/alerts/{alert_id}/responses", headers=operator)
    assert responses.status_code == 200
    summary = responses.json()
    assert summary["total_deliveries"] == 3
    assert summary["delivery_counts"]["delivered"] == 3
    assert summary["acknowledgement_count"] == 2
    assert len(summary["updates"]) == 1

    # 7. Operator resolves alert; further acknowledgements return 409.
    resolve = client.patch(
        f"/alerts/{alert_id}/status",
        headers=operator,
        json={"status": "resolved"},
    )
    assert resolve.status_code == 200
    assert resolve.json()["status"] == "resolved"

    assert client.get("/alerts/active", headers=student_a1).json() == []
    assert (
        client.post(f"/alerts/{alert_id}/acknowledge", headers=student_a2).status_code == 409
    )

    # 8. Audit trail captures the workflow actions.
    audit_rows = client.get("/audit?limit=50", headers=operator)
    assert audit_rows.status_code == 200
    actions = {row["action"] for row in audit_rows.json()}
    assert {
        "auth.login",
        "incident.submit",
        "incident.decision",
        "alert.create",
        "alert.acknowledge",
        "alert.update",
        "alert.status_change",
    } <= actions
