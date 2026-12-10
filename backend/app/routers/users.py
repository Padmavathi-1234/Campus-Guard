"""Current-user route."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.models import User
from app.rbac import current_user
from app.schemas import UserSummary

router = APIRouter(tags=["users"])


@router.get("/me", response_model=UserSummary)
def read_me(user: User = Depends(current_user)) -> User:
    return user
