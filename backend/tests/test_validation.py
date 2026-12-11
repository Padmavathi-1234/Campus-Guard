from __future__ import annotations

import pytest
from app.models import DecisionOutcome, IncidentType, Severity
from app.schemas import (
    DECISION_NOTE_MAX_LENGTH,
    DESCRIPTION_MAX_LENGTH,
    LOCATION_DETAIL_MAX_LENGTH,
    DecisionCreate,
    IncidentCreate,
)
from pydantic import ValidationError


def _valid_payload(**overrides) -> dict:
    payload = {
        "type": "fire",
        "zone_id": 1,
        "location_detail": "North stairwell, 2nd floor",
        "description": "Visible smoke near the utility room.",
        "suggested_severity": "high",
    }
    payload.update(overrides)
    return payload


def test_incident_create_accepts_valid_payload() -> None:
    model = IncidentCreate.model_validate(_valid_payload())

    assert model.type is IncidentType.FIRE
    assert model.suggested_severity is Severity.HIGH
    assert model.zone_id == 1


def test_incident_create_forbids_unknown_fields() -> None:
    with pytest.raises(ValidationError) as excinfo:
        IncidentCreate.model_validate(_valid_payload(status="approved"))

    assert "Extra inputs are not permitted" in str(excinfo.value)


def test_incident_create_rejects_overlength_location_detail() -> None:
    with pytest.raises(ValidationError):
        IncidentCreate.model_validate(
            _valid_payload(location_detail="x" * (LOCATION_DETAIL_MAX_LENGTH + 1))
        )


def test_incident_create_rejects_overlength_description() -> None:
    with pytest.raises(ValidationError):
        IncidentCreate.model_validate(
            _valid_payload(description="x" * (DESCRIPTION_MAX_LENGTH + 1))
        )


@pytest.mark.parametrize("field", ["location_detail", "description"])
def test_incident_create_rejects_blank_text(field: str) -> None:
    with pytest.raises(ValidationError):
        IncidentCreate.model_validate(_valid_payload(**{field: "   "}))


def test_incident_create_rejects_invalid_type_enum() -> None:
    with pytest.raises(ValidationError):
        IncidentCreate.model_validate(_valid_payload(type="meteor"))


def test_incident_create_rejects_invalid_severity_enum() -> None:
    with pytest.raises(ValidationError):
        IncidentCreate.model_validate(_valid_payload(suggested_severity="extreme"))


def test_incident_create_rejects_non_positive_zone_id() -> None:
    with pytest.raises(ValidationError):
        IncidentCreate.model_validate(_valid_payload(zone_id=0))


def test_decision_create_accepts_valid_payload_and_forbids_unknown_fields() -> None:
    model = DecisionCreate.model_validate({"decision": "approved", "note": " Verified "})
    assert model.decision is DecisionOutcome.APPROVED
    assert model.note == "Verified"

    with pytest.raises(ValidationError):
        DecisionCreate.model_validate({"decision": "approved", "extra": "nope"})


def test_decision_create_rejects_overlength_note_and_invalid_enum() -> None:
    with pytest.raises(ValidationError):
        DecisionCreate.model_validate(
            {"decision": "rejected", "note": "x" * (DECISION_NOTE_MAX_LENGTH + 1)}
        )

    with pytest.raises(ValidationError):
        DecisionCreate.model_validate({"decision": "escalate", "note": ""})
