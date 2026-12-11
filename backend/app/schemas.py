"""Request and response bodies for CAMPUSGUARD API endpoints.

Only what a route needs is defined here; the ORM models stay in ``app.models``.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import DecisionOutcome, IncidentStatus, IncidentType, Severity, UserRole

# bcrypt only reads the first 72 bytes of a password, so the API caps it explicitly.
PASSWORD_MAX_LENGTH = 72
LOCATION_DETAIL_MAX_LENGTH = 200
DESCRIPTION_MAX_LENGTH = 1000
DECISION_NOTE_MAX_LENGTH = 500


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


class IncidentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    type: IncidentType
    zone_id: int = Field(gt=0)
    location_detail: str = Field(min_length=1, max_length=LOCATION_DETAIL_MAX_LENGTH)
    description: str = Field(min_length=1, max_length=DESCRIPTION_MAX_LENGTH)
    suggested_severity: Severity


class IncidentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: IncidentType
    zone_id: int
    zone_name: str | None = None
    location_detail: str
    description: str
    suggested_severity: Severity
    status: IncidentStatus
    duplicate_of_id: int | None
    created_at: datetime
    updated_at: datetime


class OperatorIncidentSummary(IncidentSummary):
    reporter_id: int
    reporter_name: str
    reporter_role: UserRole


class DecisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    decision: DecisionOutcome
    note: str = Field(default="", max_length=DECISION_NOTE_MAX_LENGTH)


class DecisionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    operator_id: int
    decision: DecisionOutcome
    note: str
    status: IncidentStatus
    created_at: datetime
