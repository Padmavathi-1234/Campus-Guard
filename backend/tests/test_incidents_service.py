from __future__ import annotations

import ast
from pathlib import Path

import pytest
from app.db import make_engine
from app.models import (
    AuditLog,
    Base,
    Incident,
    IncidentStatus,
    IncidentType,
    Severity,
    User,
    UserRole,
    Zone,
)
from app.schemas import IncidentCreate
from app.services import incidents as incidents_service
from fastapi import HTTPException
from sqlalchemy.orm import sessionmaker

SERVICES_INCIDENTS_PATH = (
    Path(__file__).resolve().parents[1] / "app" / "services" / "incidents.py"
)
FORBIDDEN_IMPORTS = {"alerts", "notifications", "acks"}


@pytest.fixture
def session_factory():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def actors(session_factory) -> dict[str, object]:
    with session_factory() as session:
        hostel = Zone(name="Hostel A")
        library = Zone(name="Library")
        closed = Zone(name="Old Annex", is_active=False)
        session.add_all([hostel, library, closed])
        session.flush()

        student = User(
            name="Student A",
            email="student.a@example.test",
            role=UserRole.STUDENT,
            zone_id=hostel.id,
            password_hash="x",
        )
        other_student = User(
            name="Student B",
            email="student.b@example.test",
            role=UserRole.STUDENT,
            zone_id=library.id,
            password_hash="x",
        )
        operator = User(
            name="Operator One",
            email="operator@example.test",
            role=UserRole.OPERATOR,
            zone_id=None,
            password_hash="x",
        )
        session.add_all([student, other_student, operator])
        session.commit()
        return {
            "student": student,
            "other_student": other_student,
            "operator": operator,
            "hostel_id": hostel.id,
            "library_id": library.id,
            "closed_id": closed.id,
        }


def _payload(zone_id: int) -> IncidentCreate:
    return IncidentCreate(
        type=IncidentType.FIRE,
        zone_id=zone_id,
        location_detail="North stairwell, 2nd floor",
        description="Smoke near electrical utility closet.",
        suggested_severity=Severity.HIGH,
    )


def test_incidents_service_never_imports_alert_modules() -> None:
    tree = ast.parse(SERVICES_INCIDENTS_PATH.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.update(alias.name.split("."))
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imported.update(node.module.split("."))
            for alias in node.names:
                imported.add(alias.name)
    assert imported.isdisjoint(FORBIDDEN_IMPORTS)


def test_submit_incident_sets_pending_and_writes_audit_row(
    session_factory, actors: dict[str, object]
) -> None:
    student = actors["student"]
    hostel_id = actors["hostel_id"]
    assert isinstance(student, User)
    assert isinstance(hostel_id, int)

    with session_factory() as session:
        created = incidents_service.submit_incident(session, student, _payload(hostel_id))
        assert created.status is IncidentStatus.PENDING
        assert created.reporter_id == student.id

        audit_row = (
            session.query(AuditLog)
            .filter(AuditLog.action == "incident.submit")
            .one()
        )
        assert audit_row.actor_id == student.id
        assert audit_row.entity == "incident"
        assert audit_row.entity_id == str(created.id)


def test_submit_incident_enforces_zone_rule(
    session_factory, actors: dict[str, object]
) -> None:
    student = actors["student"]
    operator = actors["operator"]
    library_id = actors["library_id"]
    closed_id = actors["closed_id"]
    assert isinstance(student, User)
    assert isinstance(operator, User)
    assert isinstance(library_id, int)
    assert isinstance(closed_id, int)

    with session_factory() as session:
        with pytest.raises(HTTPException) as excinfo:
            incidents_service.submit_incident(session, student, _payload(library_id))
        assert excinfo.value.status_code == 403
        assert session.query(Incident).count() == 0

        op_created = incidents_service.submit_incident(
            session, operator, _payload(library_id)
        )
        assert op_created.zone_id == library_id

        with pytest.raises(HTTPException) as closed_exc:
            incidents_service.submit_incident(session, operator, _payload(closed_id))
        assert closed_exc.value.status_code == 404


def test_get_visible_incident_hides_other_users_reports_with_404(
    session_factory, actors: dict[str, object]
) -> None:
    student = actors["student"]
    other_student = actors["other_student"]
    operator = actors["operator"]
    hostel_id = actors["hostel_id"]
    assert isinstance(student, User)
    assert isinstance(other_student, User)
    assert isinstance(operator, User)
    assert isinstance(hostel_id, int)

    with session_factory() as session:
        created = incidents_service.submit_incident(session, student, _payload(hostel_id))

        assert incidents_service.get_visible_incident(session, student, created.id).id == created.id
        assert (
            incidents_service.get_visible_incident(session, operator, created.id).id == created.id
        )

        with pytest.raises(HTTPException) as hidden_exc:
            incidents_service.get_visible_incident(session, other_student, created.id)
        assert hidden_exc.value.status_code == 404
