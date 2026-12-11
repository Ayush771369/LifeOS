"""Pydantic schemas for the learning tracker module."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _normalize_required_topic(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Learning topic must not be empty.")
    if len(cleaned) > 150:
        raise ValueError("Learning topic must be at most 150 characters.")
    return cleaned


def _normalize_optional_notes(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class LearningSessionCreate(BaseModel):
    """Request payload for logging a learning session."""

    model_config = ConfigDict(extra="forbid")

    topic: str
    duration_minutes: int = Field(gt=0, le=1440)
    notes: str | None = None
    session_date: date | None = None
    project_id: int | None = None

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        return _normalize_required_topic(value)

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, value: str | None) -> str | None:
        return _normalize_optional_notes(value)


class LearningSessionUpdate(BaseModel):
    """Request payload for partial updates to a learning session."""

    model_config = ConfigDict(extra="forbid")

    topic: str | None = None
    duration_minutes: int | None = Field(default=None, gt=0, le=1440)
    notes: str | None = None
    session_date: date | None = None
    project_id: int | None = None

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Learning topic cannot be null.")
        return _normalize_required_topic(value)

    @field_validator("duration_minutes")
    @classmethod
    def validate_duration(cls, value: int | None) -> int:
        if value is None:
            raise ValueError("Duration cannot be null.")
        return value

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, value: str | None) -> str | None:
        return _normalize_optional_notes(value)

    @field_validator("session_date")
    @classmethod
    def validate_session_date(cls, value: date | None) -> date:
        if value is None:
            raise ValueError("Session date cannot be null.")
        return value


class LearningSessionRead(BaseModel):
    """Response payload representing a learning session."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    topic: str
    duration_minutes: int
    notes: str | None
    session_date: date
    project_id: int | None
    created_at: datetime
    updated_at: datetime


class LearningSummary(BaseModel):
    """Aggregated learning duration summary."""

    total_sessions: int
    total_minutes: int
    total_hours: float
