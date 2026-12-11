"""P7 hardening tests for fault injection, mid-restart retry resume, and error redaction."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

from app.auth import issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import (
    Base,
    DeadLetter,
    Delivery,
    DeliveryStatus,
    Incident,
    IncidentStatus,
    IncidentType,
    Severity,
    User,
    UserRole,
    Zone,
)
from app.services.retry import process_due_deliveries
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


def test_fault_injection_full_dlq_redrive_and_restart_resume(tmp_path) -> None:
    db_file = tmp_path / "p7_restart.db"
    db_url = f"sqlite:///{db_file}"

    dev_settings = Settings(
        app_env="development",
        jwt_secret="p7-dev-secret",
        database_url=db_url,
        delivery_max_attempts=2,
        delivery_backoff_base_seconds=5.0,
        delivery_backoff_max_seconds=30.0,
        fault_injection_enabled=True,
        retry_worker_enabled=False,
        _env_file=None,
    )

    engine = make_engine(db_url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with factory() as session:
        zone = Zone(name="Hostel A")
        session.add(zone)
        session.flush()
        student = User(
            name="Student A",
            email="student@example.test",
            role=UserRole.STUDENT,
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
        session.add_all([student, operator])
        session.flush()
        incident = Incident(
            reporter_id=student.id,
            type=IncidentType.FIRE,
            zone_id=zone.id,
            location_detail="Corridor",
            description="Smoke reported.",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        session.add(incident)
        session.commit()
        ids = {"zone_id": zone.id, "incident_id": incident.id}
        op_token = issue_token(operator, settings=dev_settings)
        student_token = issue_token(student, settings=dev_settings)

    app1 = create_app(dev_settings)

    def _override_db1() -> Iterator[Session]:
        s = factory()
        try:
            yield s
        finally:
            s.close()

    app1.dependency_overrides[get_db] = _override_db1
    with TestClient(app1) as client1:
        created = client1.post(
            "/alerts",
            headers={"Authorization": f"Bearer {op_token}"},
            json={
                "incident_id": ids["incident_id"],
                "severity": "high",
                "instructions": "Evacuate Hostel A.",
                "zone_id": ids["zone_id"],
                "campus_wide": False,
            },
        )
        assert created.status_code == 201
        alert_id = created.json()["id"]

        # Student active alert response exposes zero internal delivery error text.
        active = client1.get(
            "/alerts/active",
            headers={"Authorization": f"Bearer {student_token}"},
        )
        assert active.status_code == 200
        assert "fault injection" not in active.text.lower()
        assert "traceback" not in active.text.lower()

    # Simulate container/process restart mid-retry by disposing engine and creating a new one.
    engine.dispose()
    restarted_engine = make_engine(db_url)
    restarted_factory = sessionmaker(bind=restarted_engine, autoflush=False, expire_on_commit=False)

    # First retry after restart (fault still enabled) exhausts attempts -> DEAD + DeadLetter.
    with restarted_factory() as session:
        future_now = datetime.now(UTC) + timedelta(seconds=30)
        assert process_due_deliveries(session, now=future_now, settings=dev_settings) == 1
        dlq = session.query(DeadLetter).one()
        assert dlq.attempt_count == 2
        assert "traceback" not in dlq.final_error.lower()

    # Operator clears fault injection, lists open dead letters, and redrives.
    recovered_settings = Settings(
        app_env="development",
        jwt_secret="p7-dev-secret",
        database_url=db_url,
        delivery_max_attempts=2,
        fault_injection_enabled=False,
        retry_worker_enabled=False,
        _env_file=None,
    )
    app2 = create_app(recovered_settings)

    def _override_db2() -> Iterator[Session]:
        s = restarted_factory()
        try:
            yield s
        finally:
            s.close()

    app2.dependency_overrides[get_db] = _override_db2
    with TestClient(app2) as client2:
        open_dlqs = client2.get(
            "/dead-letters?status=open",
            headers={"Authorization": f"Bearer {op_token}"},
        )
        assert open_dlqs.status_code == 200
        assert len(open_dlqs.json()) == 1
        dlq_id = open_dlqs.json()[0]["id"]

        redriven = client2.post(
            f"/dead-letters/{dlq_id}/redrive",
            headers={"Authorization": f"Bearer {op_token}"},
        )
        assert redriven.status_code == 200

    with restarted_factory() as session:
        assert (
            process_due_deliveries(
                session,
                now=datetime.now(UTC) + timedelta(seconds=60),
                settings=recovered_settings,
            )
            == 1
        )
        delivery = session.query(Delivery).filter_by(alert_id=alert_id).one()
        assert delivery.status is DeliveryStatus.DELIVERED
        assert delivery.last_error is None

    restarted_engine.dispose()
