"""P7 hardening tests: fault injection, restart resume, rate limiting, and redaction."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from app.auth import hash_password, issue_token
from app.config import Settings
from app.db import get_db, make_engine
from app.main import create_app
from app.models import (
    AuditLog,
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
from app.services.notifications import deliver_single_in_app, sanitize_delivery_error
from app.services.rate_limit import LoginRateLimiter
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


def test_login_rate_limiter_window_and_api_429(tmp_path) -> None:
    now = [100.0]
    limiter = LoginRateLimiter(max_attempts=2, window_seconds=30.0, clock=lambda: now[0])
    assert limiter.check("127.0.0.1") == (True, 0)
    limiter.record_failure("127.0.0.1")
    assert limiter.check("127.0.0.1") == (True, 0)
    limiter.record_failure("127.0.0.1")
    allowed, retry_after = limiter.check("127.0.0.1")
    assert allowed is False
    assert retry_after >= 1
    now[0] += 31.0
    assert limiter.check("127.0.0.1") == (True, 0)

    db_url = f"sqlite:///{tmp_path / 'p7_rate_limit.db'}"
    settings = Settings(
        app_env="test",
        jwt_secret="p7-rate-limit-secret",
        database_url=db_url,
        login_rate_limit_max_attempts=3,
        login_rate_limit_window_seconds=60.0,
        _env_file=None,
    )
    engine = make_engine(db_url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as session:
        zone = Zone(name="Hostel A")
        session.add(zone)
        session.flush()
        session.add(
            User(
                name="Student A",
                email="student@example.test",
                role=UserRole.STUDENT,
                zone_id=zone.id,
                password_hash=hash_password("ValidPass123!"),
            )
        )
        session.commit()

    app = create_app(settings)

    def _override_db() -> Iterator[Session]:
        s = factory()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as client:
        for _ in range(3):
            bad = client.post(
                "/auth/login",
                json={"email": "student@example.test", "password": "wrong-password"},
            )
            assert bad.status_code == 401

        limited = client.post(
            "/auth/login",
            json={"email": "student@example.test", "password": "ValidPass123!"},
        )
        assert limited.status_code == 429
        assert int(limited.headers["Retry-After"]) >= 1
        assert limited.json() == {
            "status": 429,
            "code": "rate_limited",
            "message": "Too many login attempts. Please try again later.",
        }

    with factory() as session:
        rate_logs = (
            session.query(AuditLog)
            .filter(AuditLog.action == "auth.login_rate_limited")
            .all()
        )
        assert len(rate_logs) == 1
        assert "ValidPass123!" not in str(rate_logs[0].meta_json)

    engine.dispose()


def test_production_error_bodies_have_no_stack_trace_or_docs() -> None:
    prod_settings = Settings(
        app_env="production",
        jwt_secret="p7-real-production-secret-value",
        database_url="sqlite://",
        _env_file=None,
    )
    app = create_app(prod_settings)

    @app.get("/boom-prod")
    def _boom_prod() -> None:
        raise RuntimeError("sensitive internal detail")

    with TestClient(app, raise_server_exceptions=False) as client:
        assert client.get("/docs").status_code == 404

        boom = client.get("/boom-prod")
        assert boom.status_code == 500
        assert boom.json() == {
            "status": 500,
            "code": "internal_error",
            "message": "An unexpected error occurred.",
        }
        assert "traceback" not in boom.text.lower()
        assert "sensitive internal detail" not in boom.text.lower()

        method_err = client.delete("/health")
        assert method_err.status_code == 405
        assert method_err.json()["status"] == 405
        assert method_err.json()["code"] == "method_not_allowed"


def test_delivery_error_redacts_secrets_and_tracebacks(
    tmp_path, caplog: pytest.LogCaptureFixture
) -> None:
    sanitized = sanitize_delivery_error(
        "Upstream failed Bearer super.jwt.token password=hunter2 secret=topsecret\n"
        "Traceback (most recent call last):\n"
        '  File "app/main.py", line 1, in <module>'
    )
    assert "super.jwt.token" not in sanitized
    assert "hunter2" not in sanitized
    assert "topsecret" not in sanitized
    assert "traceback" not in sanitized.lower()
    assert "\n" not in sanitized
    assert "Bearer [REDACTED]" in sanitized
    assert "password=[REDACTED]" in sanitized
    assert "secret=[REDACTED]" in sanitized

    db_url = f"sqlite:///{tmp_path / 'p7_redaction.db'}"
    settings = Settings(
        app_env="test",
        jwt_secret="p7-redaction-secret",
        database_url=db_url,
        delivery_max_attempts=1,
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
            location_detail="Lab",
            description="Smoke",
            suggested_severity=Severity.HIGH,
            status=IncidentStatus.APPROVED,
        )
        session.add(incident)
        session.flush()
        from app.models import Alert, DeliveryChannel

        alert = Alert(
            incident_id=incident.id,
            type=IncidentType.FIRE,
            severity=Severity.HIGH,
            instructions="Evacuate",
            zone_id=zone.id,
            created_by=operator.id,
        )
        session.add(alert)
        session.flush()
        delivery = Delivery(
            alert_id=alert.id,
            user_id=student.id,
            channel=DeliveryChannel.IN_APP,
            status=DeliveryStatus.PENDING,
        )
        session.add(delivery)
        session.commit()

        def _leaky_transport(_d: Delivery) -> None:
            raise RuntimeError(
                "Gateway failed token=secret-tok-123\nTraceback (most recent call last):\n  boom"
            )

        with caplog.at_level(logging.WARNING):
            deliver_single_in_app(session, delivery, settings=settings, transport=_leaky_transport)
            session.commit()

        assert delivery.status is DeliveryStatus.DEAD
        assert delivery.last_error is not None
        assert "secret-tok-123" not in delivery.last_error
        assert "traceback" not in delivery.last_error.lower()
        dlq = session.query(DeadLetter).one()
        assert "secret-tok-123" not in dlq.final_error
        assert "traceback" not in dlq.final_error.lower()

    assert "secret-tok-123" not in caplog.text
    assert "traceback" not in caplog.text.lower()
    engine.dispose()


def test_real_app_protected_routes_enforce_401_and_403_rbac(tmp_path) -> None:
    db_url = f"sqlite:///{tmp_path / 'p7_rbac.db'}"
    settings = Settings(
        app_env="test",
        jwt_secret="p7-rbac-secret",
        database_url=db_url,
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
            email="stu@example.test",
            role=UserRole.STUDENT,
            zone_id=zone.id,
            password_hash="x",
        )
        staff = User(
            name="Staff A",
            email="staff@example.test",
            role=UserRole.STAFF,
            zone_id=zone.id,
            password_hash="x",
        )
        operator = User(
            name="Operator One",
            email="op@example.test",
            role=UserRole.OPERATOR,
            zone_id=None,
            password_hash="x",
        )
        session.add_all([student, staff, operator])
        session.commit()
        tokens = {
            "student": issue_token(student, settings=settings),
            "staff": issue_token(staff, settings=settings),
            "operator": issue_token(operator, settings=settings),
        }

    app = create_app(settings)

    def _override_db() -> Iterator[Session]:
        s = factory()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _override_db

    operator_only_routes: list[tuple[str, str, dict | None]] = [
        ("GET", "/incidents", None),
        (
            "POST",
            "/incidents/1/decision",
            {"decision": "approved", "note": "ok"},
        ),
        (
            "POST",
            "/incidents/1/duplicate",
            {"duplicate_of_id": 2},
        ),
        (
            "POST",
            "/alerts",
            {
                "incident_id": 1,
                "severity": "high",
                "instructions": "Evacuate",
                "zone_id": 1,
                "campus_wide": False,
            },
        ),
        ("GET", "/alerts", None),
        ("POST", "/alerts/1/updates", {"message": "Update"}),
        ("PATCH", "/alerts/1/status", {"status": "resolved"}),
        ("GET", "/alerts/1/responses", None),
        ("GET", "/alerts/1/assist", None),
        ("PATCH", "/alerts/assist/1", None),
        ("GET", "/audit", None),
        ("GET", "/dead-letters", None),
        ("POST", "/dead-letters/1/redrive", None),
        ("PATCH", "/users/1/role", {"role": "operator"}),
        (
            "POST",
            "/safety-updates",
            {"title": "Advisory", "body": "Stay clear of gate 2.", "campus_wide": True},
        ),
    ]

    with TestClient(app) as client:
        for method, path, payload in operator_only_routes:
            assert client.request(method, path, json=payload).status_code == 401
            for role in ("student", "staff"):
                resp = client.request(
                    method,
                    path,
                    headers={"Authorization": f"Bearer {tokens[role]}"},
                    json=payload,
                )
                assert resp.status_code == 403, f"{method} {path} for {role} got {resp.status_code}"

        # Operator cannot acknowledge alerts or submit assistance requests (student/staff only).
        assert client.post("/alerts/1/acknowledge").status_code == 401
        op_ack = client.post(
            "/alerts/1/acknowledge",
            headers={"Authorization": f"Bearer {tokens['operator']}"},
        )
        assert op_ack.status_code == 403

        assert client.post("/alerts/1/assist", json={"note": "Need help"}).status_code == 401
        op_assist = client.post(
            "/alerts/1/assist",
            headers={"Authorization": f"Bearer {tokens['operator']}"},
            json={"note": "Need help"},
        )
        assert op_assist.status_code == 403

        # Safety updates listing requires authentication.
        assert client.get("/safety-updates").status_code == 401

        # Student cannot list or create users.
        assert client.get("/users").status_code == 401
        assert (
            client.get(
                "/users",
                headers={"Authorization": f"Bearer {tokens['student']}"},
            ).status_code
            == 403
        )

    engine.dispose()
