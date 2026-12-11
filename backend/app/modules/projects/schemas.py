"""Pydantic schemas for the projects module."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

ProjectStatus = Literal["planned", "active", "paused", "completed"]


def _normalize_required_name(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Project name must not be empty.")
    if len(cleaned) > 150:
        raise ValueError("Project name must be at most 150 characters.")
    return cleaned


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class ProjectCreate(BaseModel):
    """Request payload for creating a project."""

    model_config = ConfigDict(extra="forbid")

    name: str
    description: str | None = None
    status: ProjectStatus = "active"
    deadline: date | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _normalize_required_name(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return _normalize_optional_text(value)


class ProjectUpdate(BaseModel):
    """Request payload for partial project updates."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    description: str | None = None
    status: ProjectStatus | None = None
    deadline: date | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Project name cannot be null.")
        return _normalize_required_name(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return _normalize_optional_text(value)

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: ProjectStatus | None) -> ProjectStatus:
        if value is None:
            raise ValueError("Project status cannot be null.")
        return value


class ProjectRead(BaseModel):
    """Response payload representing a project."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    status: ProjectStatus
    deadline: date | None
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime
