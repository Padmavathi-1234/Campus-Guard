from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from app.auth import verify_password
from app.config import Settings
from app.db import make_engine
from app.models import AuditLog, Base, User, UserRole, Zone
from app.seed import ILLUSTRATIVE_ZONES, SeedRefusedError, seed_database
from sqlalchemy.orm import Session

BACKEND_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def session():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
    Base.metadata.drop_all(engine)
    engine.dispose()


def _dev_settings(**overrides) -> Settings:
    values = {
        "app_env": "development",
        "jwt_secret": "dev-test-secret",
        "database_url": "sqlite://",
        "_env_file": None,
        **overrides,
    }
    return Settings(**values)


@pytest.mark.parametrize("env", ["production", "test"])
def test_seed_refuses_outside_development(session: Session, env: str) -> None:
    kwargs = {"app_env": env, "database_url": "sqlite://", "_env_file": None}
    if env == "production":
        kwargs["jwt_secret"] = "a-real-production-secret"
    else:
        kwargs["jwt_secret"] = "test-secret"
    settings = Settings(**kwargs)

    with pytest.raises(SeedRefusedError):
        seed_database(session, settings)

    assert session.query(Zone).count() == 0
    assert session.query(User).count() == 0
    assert session.query(AuditLog).count() == 0


def test_seed_cli_refuses_in_production_and_test(tmp_path: Path) -> None:
    db_path = tmp_path / "refuse.db"
    for env_name in ("production", "test"):
        env = os.environ.copy()
        env["APP_ENV"] = env_name
        env["DATABASE_URL"] = f"sqlite:///{db_path}"
        env["JWT_SECRET"] = "cli-test-secret"

        result = subprocess.run(
            [sys.executable, "-m", "app.seed"],
            cwd=BACKEND_ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode != 0
        assert "development" in result.stderr.lower()


def test_seed_creates_expected_zones_and_users_in_development(session: Session) -> None:
    settings = _dev_settings(seed_password="DevSeedPassword123!")

    result = seed_database(session, settings)

    assert result.zones_created == len(ILLUSTRATIVE_ZONES)
    assert result.users_created == 3
    assert result.generated_password is None

    zone_names = [zone.name for zone in session.query(Zone).order_by(Zone.id).all()]
    assert zone_names == list(ILLUSTRATIVE_ZONES)

    hostel = session.query(Zone).filter(Zone.name == "Hostel A").one()
    users = session.query(User).order_by(User.id).all()
    by_role = {user.role: user for user in users}

    assert set(by_role.keys()) == {UserRole.STUDENT, UserRole.STAFF, UserRole.OPERATOR}
    assert by_role[UserRole.STUDENT].zone_id == hostel.id
    assert by_role[UserRole.STAFF].zone_id == hostel.id
    assert by_role[UserRole.OPERATOR].zone_id is None

    for user in users:
        assert user.is_active is True
        assert verify_password("DevSeedPassword123!", user.password_hash)

    audit_entry = session.query(AuditLog).filter(AuditLog.action == "seed.completed").one()
    assert audit_entry.actor_id is None
    assert audit_entry.entity == "system"


def test_seed_generates_password_once_when_seed_password_empty(session: Session) -> None:
    settings = _dev_settings(seed_password="")

    result = seed_database(session, settings)

    assert result.users_created == 3
    assert result.generated_password is not None
    assert len(result.generated_password) >= 16

    for user in session.query(User).all():
        assert verify_password(result.generated_password, user.password_hash)


def test_seed_is_idempotent_on_second_run(session: Session) -> None:
    settings = _dev_settings(seed_password="")

    first = seed_database(session, settings)
    second = seed_database(session, settings)

    assert first.zones_created == len(ILLUSTRATIVE_ZONES)
    assert first.users_created == 3
    assert second.zones_created == 0
    assert second.users_created == 0
    assert second.generated_password is None
    assert session.query(Zone).count() == len(ILLUSTRATIVE_ZONES)
    assert session.query(User).count() == 3
    assert session.query(AuditLog).filter(AuditLog.action == "seed.completed").count() == 1
