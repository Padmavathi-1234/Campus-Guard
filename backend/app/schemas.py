"""Request and response bodies for the identity endpoints.

Only what a route needs is defined here; the ORM models stay in ``app.models``.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.models import UserRole

# bcrypt only reads the first 72 bytes of a password, so the API caps it explicitly.
PASSWORD_MAX_LENGTH = 72


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: UserRole
    zone_id: int | None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


class ZoneSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
