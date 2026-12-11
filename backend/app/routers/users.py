"""User profile, registration, and role-management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User, UserRole
from app.rbac import current_user, require_roles
from app.schemas import UserCreate, UserRoleUpdate, UserSummary
from app.services import users as users_service

router = APIRouter(tags=["users"])

_STAFF_OR_OPERATOR = require_roles(UserRole.STAFF, UserRole.OPERATOR)
_OPERATOR_ONLY = require_roles(UserRole.OPERATOR)


@router.get("/me", response_model=UserSummary)
def read_me(user: User = Depends(current_user)) -> User:
    return user


@router.get("/users", response_model=list[UserSummary])
def list_users(
    actor: User = Depends(_STAFF_OR_OPERATOR),
    db: Session = Depends(get_db),
) -> list[User]:
    return users_service.list_users(db, actor)


@router.post("/users", response_model=UserSummary, status_code=201)
def create_user(
    body: UserCreate,
    actor: User = Depends(_STAFF_OR_OPERATOR),
    db: Session = Depends(get_db),
) -> User:
    return users_service.create_user(db, actor, body)


@router.patch("/users/{user_id}/role", response_model=UserSummary)
def update_user_role(
    user_id: int,
    body: UserRoleUpdate,
    operator: User = Depends(_OPERATOR_ONLY),
    db: Session = Depends(get_db),
) -> User:
    return users_service.update_user_role(db, operator, user_id, body)
