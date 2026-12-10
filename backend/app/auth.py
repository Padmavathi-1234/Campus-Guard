"""Password hashing and JWT issue/verify (security model 04 section 7).

Tokens carry only routing hints (role, zone). The database stays authoritative on every
request: the RBAC layer reloads the user and rejects inactive or forged claims.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from fastapi import HTTPException
from passlib.context import CryptContext

from app.config import Settings
from app.models import User, UserRole

TOKEN_ALGORITHM = "HS256"
INVALID_TOKEN_MESSAGE = "Invalid or expired token."

_password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return _password_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return _password_context.verify(plain_password, password_hash)
    except ValueError:
        return False


def issue_token(
    user: User,
    *,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> str:
    settings = settings or Settings()
    issued_at = now or datetime.now(UTC)
    payload = {
        "sub": str(user.id),
        "role": UserRole(user.role).value,
        "zone_id": user.zone_id,
        "iat": issued_at,
        "exp": issued_at + timedelta(minutes=settings.jwt_expiry_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=TOKEN_ALGORITHM)


def verify_token(token: str, *, settings: Settings | None = None) -> dict[str, Any]:
    settings = settings or Settings()
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[TOKEN_ALGORITHM],
            options={"require": ["exp", "sub", "role"]},
        )
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail=INVALID_TOKEN_MESSAGE) from exc

    try:
        claims["sub"] = int(claims["sub"])
        claims["role"] = UserRole(claims["role"])
        if claims.get("zone_id") is not None:
            claims["zone_id"] = int(claims["zone_id"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=401, detail=INVALID_TOKEN_MESSAGE) from exc

    return claims
