"""Pydantic models for symptom log data."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator


def current_utc_time() -> datetime:
    """Return the current timezone-aware UTC time."""
    return datetime.now(timezone.utc)


class PatientConfig(BaseModel):
    """The configured patient identity for this single-patient application."""

    patient_id: str


class SymptomLog(BaseModel):
    """A symptom entry submitted by a patient."""

    patient_id: str = Field(min_length=1, max_length=100)
    symptom_description: str = Field(min_length=1, max_length=500)
    severity: int = Field(strict=True, ge=1, le=10)
    timestamp: datetime = Field(default_factory=current_utc_time)

    @field_validator("patient_id", "symptom_description")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        """Trim text fields and reject values containing only whitespace."""
        cleaned_value = value.strip()
        if not cleaned_value:
            raise ValueError("This field cannot be blank.")
        return cleaned_value

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        """Require a timezone-aware timestamp and normalize it to UTC."""
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must include a timezone.")
        return value.astimezone(timezone.utc)


class SymptomCreated(SymptomLog):
    """A successfully stored symptom log with a confirmation message."""

    message: str
