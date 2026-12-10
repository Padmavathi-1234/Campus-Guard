"""Role and zone enforcement.

The token is only a hint: every request reloads the user from the database, so a forged
role or zone claim cannot change what the caller may do, and a deactivated account is
rejected immediately.
"""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth import INVALID_TOKEN_MESSAGE, verify_token
from app.db import get_db
from app.models import User, UserRole

_bearer = HTTPBearer(auto_error=False)


def token_claims(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict:
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=401, detail=INVALID_TOKEN_MESSAGE)
    return verify_token(credentials.credentials, settings=request.app.state.settings)


def current_user(
    claims: dict = Depends(token_claims),
    db: Session = Depends(get_db),
) -> User:
    user = db.get(User, claims["sub"])
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail=INVALID_TOKEN_MESSAGE)
    return user


def require_roles(*roles: UserRole) -> Callable[..., User]:
    allowed = set(roles)

    def dependency(user: User = Depends(current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to perform this action.",
            )
        return user

    return dependency


def scope_zone(user: User, requested_zone_id: int | None) -> int | None:
    """Resolve the zone a query may touch.

    Operators may ask for any zone or for all zones (None). Everyone else is pinned to
    their database zone and may not ask for another one.
    """

    if user.role is UserRole.OPERATOR:
        return requested_zone_id
    if requested_zone_id is not None and requested_zone_id != user.zone_id:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to view another zone.",
        )
    return user.zone_id
