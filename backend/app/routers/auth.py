"""Login router.

One generic 401 for every failure, so the response cannot be used to discover which
emails exist. Both outcomes write an audit row; the failure row stores a hash of the
normalised email and never the password (G6, G9, G11).
"""

from __future__ import annotations

import hashlib

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import issue_token, verify_password
from app.db import get_db
from app.models import User, Zone
from app.schemas import LoginRequest, RegisterRequest, TokenResponse, ZoneSummary
from app.services import audit
from app.services.rate_limit import LoginRateLimiter
from app.services.users import register_student

router = APIRouter(prefix="/auth", tags=["auth"])

INVALID_CREDENTIALS = "Invalid email or password."
RATE_LIMITED_MESSAGE = "Too many login attempts. Please try again later."


def _email_fingerprint(email: str) -> str:
    normalised = email.strip().lower().encode("utf-8")
    return hashlib.sha256(normalised).hexdigest()[:32]


def _client_key(request: Request) -> str:
    return request.client.host if request.client is not None and request.client.host else "unknown"


@router.post("/login", response_model=TokenResponse)
def login(
    body: LoginRequest, request: Request, db: Session = Depends(get_db)
) -> TokenResponse:
    email = body.email.strip().lower()
    email_hash = _email_fingerprint(email)
    limiter: LoginRateLimiter | None = getattr(request.app.state, "login_rate_limiter", None)
    client_key = _client_key(request)

    if limiter is not None:
        allowed, retry_after = limiter.check(client_key)
        if not allowed:
            audit.record(
                db,
                action="auth.login_rate_limited",
                actor_id=None,
                entity="user",
                meta={"email_sha256_32": email_hash},
            )
            db.commit()
            raise HTTPException(
                status_code=429,
                detail=RATE_LIMITED_MESSAGE,
                headers={"Retry-After": str(retry_after)},
            )

    user = db.scalar(select(User).where(func.lower(User.email) == email))

    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        if limiter is not None:
            limiter.record_failure(client_key)
        audit.record(
            db,
            action="auth.login_failed",
            actor_id=None,
            entity="user",
            meta={"email_sha256_32": email_hash},
        )
        db.commit()
        raise HTTPException(status_code=401, detail=INVALID_CREDENTIALS)

    audit.record(
        db,
        action="auth.login",
        actor_id=user.id,
        entity="user",
        entity_id=user.id,
    )
    db.commit()

    return TokenResponse(
        access_token=issue_token(user, settings=request.app.state.settings), user=user
    )


@router.get("/zones", response_model=list[ZoneSummary])
def list_public_zones(db: Session = Depends(get_db)) -> list[Zone]:
    """Active campus zones for the self-registration form."""

    statement = select(Zone).where(Zone.is_active.is_(True)).order_by(Zone.name)
    return list(db.scalars(statement))


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(
    body: RegisterRequest, request: Request, db: Session = Depends(get_db)
) -> TokenResponse:
    """Self-register as a Student by default and return an active session token."""

    user = register_student(db, body)
    return TokenResponse(
        access_token=issue_token(user, settings=request.app.state.settings), user=user
    )
