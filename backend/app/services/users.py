"""User registration and role-assignment service (G3, G6).

- Staff can create student accounts only.
- Operators can create student, staff, or operator accounts and update user roles.
"""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import User, UserRole, Zone
from app.schemas import RegisterRequest, UserCreate, UserRoleUpdate
from app.services import audit


def list_users(db: Session, actor: User) -> list[User]:
    """List active users visible to staff (students) or operators (all)."""

    if actor.role is UserRole.STAFF:
        statement = select(User).where(User.role == UserRole.STUDENT).order_by(User.id.asc())
    elif actor.role is UserRole.OPERATOR:
        statement = select(User).order_by(User.id.asc())
    else:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )
    return list(db.scalars(statement))


def _validate_zone_for_role(db: Session, role: UserRole, zone_id: int | None) -> int | None:
    if role in {UserRole.STUDENT, UserRole.STAFF}:
        if zone_id is None:
            raise HTTPException(
                status_code=422,
                detail="Zone is required for student and staff accounts.",
            )
    if zone_id is not None:
        zone = db.get(Zone, zone_id)
        if zone is None or not zone.is_active:
            raise HTTPException(status_code=422, detail="Zone not found or inactive.")
    return zone_id


def create_user(db: Session, actor: User, payload: UserCreate) -> User:
    """Register a new user account according to actor role permissions."""

    if actor.role is UserRole.STAFF:
        if payload.role is not UserRole.STUDENT:
            raise HTTPException(
                status_code=403,
                detail="Staff members can only create student accounts.",
            )
    elif actor.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    normalized_email = payload.email.strip().lower()
    if "@" not in normalized_email:
        raise HTTPException(status_code=422, detail="Enter a valid email address.")

    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    zone_id = _validate_zone_for_role(db, payload.role, payload.zone_id)

    user = User(
        name=payload.name,
        email=normalized_email,
        role=payload.role,
        zone_id=zone_id,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        ) from exc

    audit.record(
        db,
        action="user.create",
        actor_id=actor.id,
        entity="user",
        entity_id=user.id,
        meta={"role": user.role.value, "zone_id": user.zone_id},
    )
    db.commit()
    db.refresh(user)
    return user


def register_student(db: Session, payload: RegisterRequest) -> User:
    """Self-register a new account directly as Student (never operator, ADR-010)."""

    normalized_email = payload.email.strip().lower()
    if "@" not in normalized_email:
        raise HTTPException(status_code=422, detail="Enter a valid email address.")

    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    zone_id = _validate_zone_for_role(db, UserRole.STUDENT, payload.zone_id)

    user = User(
        name=payload.name,
        email=normalized_email,
        role=UserRole.STUDENT,
        zone_id=zone_id,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        ) from exc

    audit.record(
        db,
        action="user.self_register",
        actor_id=user.id,
        entity="user",
        entity_id=user.id,
        meta={"role": UserRole.STUDENT.value, "zone_id": user.zone_id},
    )
    db.commit()
    db.refresh(user)
    return user


def update_user_role(
    db: Session,
    operator: User,
    target_user_id: int,
    payload: UserRoleUpdate,
) -> User:
    """Assign a user's role (operator only, e.g. promoting staff to operator)."""

    if operator.role is not UserRole.OPERATOR:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this action.",
        )

    target = db.get(User, target_user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found.")

    next_zone_id = payload.zone_id if payload.zone_id is not None else target.zone_id
    if payload.role in {UserRole.STUDENT, UserRole.STAFF}:
        _validate_zone_for_role(db, payload.role, next_zone_id)
    elif payload.zone_id is not None:
        _validate_zone_for_role(db, payload.role, payload.zone_id)

    previous_role = target.role.value
    target.role = payload.role
    if payload.zone_id is not None:
        target.zone_id = payload.zone_id
    elif payload.role is UserRole.OPERATOR:
        target.zone_id = None

    audit.record(
        db,
        action="user.role_update",
        actor_id=operator.id,
        entity="user",
        entity_id=target.id,
        meta={"previous_role": previous_role, "role": target.role.value},
    )
    db.commit()
    db.refresh(target)
    return target
