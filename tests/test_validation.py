"""Tests for symptom request validation."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas import SymptomLog


def valid_symptom_data() -> dict[str, object]:
    """Return a valid symptom payload for schema tests."""
    return {
        "patient_id": "patient-001",
        "symptom_description": "Headache",
        "severity": 4,
        "timestamp": "2026-12-01T08:00:00Z",
    }


def test_symptom_log_accepts_valid_input() -> None:
    """Accept valid symptom details and trim surrounding whitespace."""
    payload = valid_symptom_data()
    payload["symptom_description"] = "  Headache  "

    symptom = SymptomLog.model_validate(payload)

    assert symptom.symptom_description == "Headache"
    assert symptom.severity == 4
    assert symptom.timestamp == datetime(2026, 12, 1, 8, tzinfo=timezone.utc)


@pytest.mark.parametrize("description", ["", " ", "   "])
def test_symptom_log_rejects_blank_description(description: str) -> None:
    """Reject missing or whitespace-only symptom descriptions."""
    payload = valid_symptom_data()
    payload["symptom_description"] = description

    with pytest.raises(ValidationError):
        SymptomLog.model_validate(payload)


@pytest.mark.parametrize("severity", [0, 11, -1, 5.5, "5"])
def test_symptom_log_rejects_invalid_severity(severity: object) -> None:
    """Accept only integer severity values from 1 through 10."""
    payload = valid_symptom_data()
    payload["severity"] = severity

    with pytest.raises(ValidationError):
        SymptomLog.model_validate(payload)


@pytest.mark.parametrize(
    "timestamp",
    ["2026-12-01T08:00:00", datetime(2026, 12, 1, 8)],
)
def test_symptom_log_rejects_timezone_naive_timestamp(
    timestamp: str | datetime,
) -> None:
    """Require timestamps to specify a timezone."""
    payload = valid_symptom_data()
    payload["timestamp"] = timestamp

    with pytest.raises(ValidationError, match="timezone"):
        SymptomLog.model_validate(payload)


def test_symptom_log_converts_timestamp_to_utc() -> None:
    """Normalize timestamps with other offsets to UTC."""
    payload = valid_symptom_data()
    payload["timestamp"] = "2026-12-01T13:30:00+05:30"

    symptom = SymptomLog.model_validate(payload)

    assert symptom.timestamp == datetime(2026, 12, 1, 8, tzinfo=timezone.utc)


def test_symptom_log_defaults_timestamp_to_utc_now() -> None:
    """Provide a timezone-aware timestamp when one is omitted."""
    payload = valid_symptom_data()
    payload.pop("timestamp")

    symptom = SymptomLog.model_validate(payload)

    assert symptom.timestamp.tzinfo == timezone.utc
