"""Request and response bodies for CAMPUSGUARD API endpoints.

Only what a route needs is defined here; the ORM models stay in ``app.models``.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models import (
    AlertStatus,
    AssistanceRequestStatus,
    DecisionOutcome,
    DeliveryChannel,
    IncidentStatus,
    IncidentType,
    Severity,
    UserRole,
)

# bcrypt only reads the first 72 bytes of a password, so the API caps it explicitly.
PASSWORD_MAX_LENGTH = 72
LOCATION_DETAIL_MAX_LENGTH = 200
DESCRIPTION_MAX_LENGTH = 1000
DECISION_NOTE_MAX_LENGTH = 500
INSTRUCTIONS_MAX_LENGTH = 1000
ALERT_UPDATE_MESSAGE_MAX_LENGTH = 500
ASSISTANCE_NOTE_MAX_LENGTH = 300
SAFETY_UPDATE_TITLE_MAX_LENGTH = 120
SAFETY_UPDATE_BODY_MAX_LENGTH = 1000


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=PASSWORD_MAX_LENGTH)
    zone_id: int = Field(gt=0)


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


class AlertCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    incident_id: int = Field(gt=0)
    severity: Severity
    instructions: str = Field(min_length=1, max_length=INSTRUCTIONS_MAX_LENGTH)
    zone_id: int | None = Field(default=None, gt=0)
    campus_wide: bool = False

    @model_validator(mode="after")
    def _validate_scope(self) -> AlertCreate:
        if self.campus_wide:
            if self.zone_id is not None:
                raise ValueError("campus_wide alerts must not specify zone_id.")
        elif self.zone_id is None:
            raise ValueError("zone_id is required unless campus_wide is true.")
        return self


class AlertSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    type: IncidentType
    severity: Severity
    instructions: str
    zone_id: int | None
    zone_name: str | None = None
    status: AlertStatus
    created_by: int
    created_at: datetime
    updated_at: datetime


class ActiveAlertSummary(AlertSummary):
    acknowledged: bool = False
    acknowledged_at: datetime | None = None


class AcknowledgementSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alert_id: int
    user_id: int
    created_at: datetime


class AlertUpdateCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=ALERT_UPDATE_MESSAGE_MAX_LENGTH)


class AlertUpdateSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alert_id: int
    message: str
    created_by: int
    created_at: datetime


class AlertStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: AlertStatus


class DeliveryStatusCounts(BaseModel):
    pending: int = 0
    delivered: int = 0
    failed: int = 0
    dead: int = 0
    cancelled: int = 0


class AssistanceRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    note: str = Field(default="", max_length=ASSISTANCE_NOTE_MAX_LENGTH)


class AssistanceRequestSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alert_id: int
    user_id: int
    user_name: str | None = None
    note: str
    status: AssistanceRequestStatus
    created_at: datetime
    handled_at: datetime | None = None


class AlertResponseSummary(BaseModel):
    alert_id: int
    status: AlertStatus
    delivery_counts: DeliveryStatusCounts
    total_deliveries: int
    acknowledgement_count: int
    updates: list[AlertUpdateSummary]
    open_assistance_count: int = 0
    assistance_requests: list[AssistanceRequestSummary] = Field(default_factory=list)


class DuplicateMarkCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    duplicate_of_id: int = Field(gt=0)
    note: str = Field(default="", max_length=DECISION_NOTE_MAX_LENGTH)


class SafetyUpdateCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=SAFETY_UPDATE_TITLE_MAX_LENGTH)
    body: str = Field(min_length=1, max_length=SAFETY_UPDATE_BODY_MAX_LENGTH)
    zone_id: int | None = Field(default=None, gt=0)
    campus_wide: bool = False

    @model_validator(mode="after")
    def _validate_scope(self) -> SafetyUpdateCreate:
        if self.campus_wide:
            if self.zone_id is not None:
                raise ValueError("campus_wide safety updates must not specify zone_id.")
        elif self.zone_id is None:
            raise ValueError("zone_id is required unless campus_wide is true.")
        return self


class SafetyUpdateSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    body: str
    zone_id: int | None
    zone_name: str | None = None
    campus_wide: bool
    created_at: datetime


class AuditLogSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_id: int | None
    actor_name: str | None = None
    action: str
    entity: str
    entity_id: str | None
    meta_json: dict[str, Any]
    created_at: datetime


class DeadLetterSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    delivery_id: int
    alert_id: int
    alert_type: IncidentType | None = None
    user_id: int
    user_name: str | None = None
    channel: DeliveryChannel
    final_error: str
    attempt_count: int
    created_at: datetime
    redriven_at: datetime | None = None


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=PASSWORD_MAX_LENGTH)
    role: UserRole
    zone_id: int | None = Field(default=None, gt=0)


class UserRoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: UserRole
    zone_id: int | None = Field(default=None, gt=0)
