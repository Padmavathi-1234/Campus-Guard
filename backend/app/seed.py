"""Development-only database seed (G12).

Run explicitly via ``python -m app.seed``. Refuses unless ``APP_ENV=development``.
Passwords come from ``SEED_PASSWORD`` or a random value generated and printed once.
"""

from __future__ import annotations

import secrets
import sys
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.config import Settings
from app.db import make_engine
from app.models import User, UserRole, Zone
from app.schemas import PASSWORD_MAX_LENGTH
from app.services import audit

# Illustrative campus zone names until the campus confirms (ADR-005 / OQ-005).
ILLUSTRATIVE_ZONES: tuple[str, ...] = (
    "Hostel A",
    "Academic Block",
    "Library",
    "Canteen",
    "Sports Ground",
)


@dataclass(frozen=True)
class SeedAccountSpec:
    name: str
    email: str
    role: UserRole
    zone_name: str | None


DEMO_ACCOUNTS: tuple[SeedAccountSpec, ...] = (
    SeedAccountSpec(
        name="Demo Student",
        email="student@campusguard.local",
        role=UserRole.STUDENT,
        zone_name="Hostel A",
    ),
    SeedAccountSpec(
        name="Demo Staff",
        email="staff@campusguard.local",
        role=UserRole.STAFF,
        zone_name="Hostel A",
    ),
    SeedAccountSpec(
        name="Demo Operator",
        email="operator@campusguard.local",
        role=UserRole.OPERATOR,
        zone_name=None,
    ),
)


class SeedRefusedError(RuntimeError):
    """Raised when seeding is attempted outside APP_ENV=development."""


@dataclass(frozen=True)
class SeedResult:
    zones_created: int
    users_created: int
    accounts: tuple[SeedAccountSpec, ...]
    generated_password: str | None


def _resolve_password(settings: Settings) -> tuple[str, str | None]:
    if settings.seed_password:
        if len(settings.seed_password.encode("utf-8")) > PASSWORD_MAX_LENGTH:
            raise ValueError(
                f"SEED_PASSWORD exceeds bcrypt's {PASSWORD_MAX_LENGTH}-byte maximum."
            )
        return settings.seed_password, None
    generated = secrets.token_urlsafe(16)
    return generated, generated


def seed_database(db: Session, settings: Settings) -> SeedResult:
    """Create illustrative zones and demo accounts when APP_ENV=development."""

    if settings.app_env != "development":
        raise SeedRefusedError(
            f"Refusing to seed when APP_ENV={settings.app_env!r}; "
            "seed runs only when APP_ENV=development (G12)."
        )

    zones_by_name: dict[str, Zone] = {
        zone.name: zone for zone in db.scalars(select(Zone)).all()
    }
    zones_created = 0
    for zone_name in ILLUSTRATIVE_ZONES:
        if zone_name not in zones_by_name:
            zone = Zone(name=zone_name, is_active=True)
            db.add(zone)
            zones_by_name[zone_name] = zone
            zones_created += 1
    db.flush()

    existing_emails = {
        email.lower() for email in db.scalars(select(User.email)).all()
    }
    pending_accounts = [
        spec for spec in DEMO_ACCOUNTS if spec.email.lower() not in existing_emails
    ]

    generated_password: str | None = None
    users_created = 0
    if pending_accounts:
        raw_password, generated_password = _resolve_password(settings)
        for spec in pending_accounts:
            zone_id = (
                zones_by_name[spec.zone_name].id
                if spec.zone_name is not None
                else None
            )
            user = User(
                name=spec.name,
                email=spec.email,
                role=spec.role,
                zone_id=zone_id,
                password_hash=hash_password(raw_password),
                is_active=True,
            )
            db.add(user)
            users_created += 1

    if zones_created > 0 or users_created > 0:
        audit.record(
            db,
            action="seed.completed",
            actor_id=None,
            entity="system",
            meta={
                "zones_created": zones_created,
                "users_created": users_created,
                "zone_count": db.scalar(select(func.count(Zone.id))) or len(zones_by_name),
            },
        )
    db.commit()

    return SeedResult(
        zones_created=zones_created,
        users_created=users_created,
        accounts=DEMO_ACCOUNTS,
        generated_password=generated_password,
    )


def main() -> int:
    settings = Settings()
    if settings.app_env != "development":
        print(
            f"Refusing to seed when APP_ENV={settings.app_env!r}; "
            "set APP_ENV=development.",
            file=sys.stderr,
        )
        return 1

    engine = make_engine(settings.database_url)
    try:
        with Session(engine, autoflush=False, expire_on_commit=False) as session:
            result = seed_database(session, settings)
    finally:
        engine.dispose()

    print(
        f"Seed complete: {result.zones_created} zone(s) created, "
        f"{result.users_created} user(s) created."
    )
    for account in result.accounts:
        zone_label = account.zone_name or "Campus-wide"
        print(f"  - {account.role.value}: {account.email} ({zone_label})")
    if result.generated_password is not None:
        print(f"Generated development password (printed once): {result.generated_password}")
    elif result.users_created > 0:
        print("Password set from SEED_PASSWORD environment variable.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
