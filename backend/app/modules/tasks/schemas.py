"""Pydantic schemas for the tasks module."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

TaskStatus = Literal["todo", "in_progress", "done"]
TaskPriority = Literal["low", "medium", "high"]
TaskDueFilter = Literal["today", "overdue"]


def _normalize_required_title(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Task title must not be empty.")
    if len(cleaned) > 200:
        raise ValueError("Task title must be at most 200 characters.")
    return cleaned


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class TaskCreate(BaseModel):
    """Request payload for creating a task."""

    model_config = ConfigDict(extra="forbid")

    title: str
    description: str | None = None
    status: TaskStatus = "todo"
    priority: TaskPriority = "medium"
    due_date: date | None = None
    project_id: int | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return _normalize_required_title(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return _normalize_optional_text(value)


class TaskUpdate(BaseModel):
    """Request payload for partial task updates."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    description: str | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: date | None = None
    project_id: int | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Task title cannot be null.")
        return _normalize_required_title(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return _normalize_optional_text(value)

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: TaskStatus | None) -> TaskStatus:
        if value is None:
            raise ValueError("Task status cannot be null.")
        return value

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, value: TaskPriority | None) -> TaskPriority:
        if value is None:
            raise ValueError("Task priority cannot be null.")
        return value


class TaskRead(BaseModel):
    """Response payload representing a task."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: date | None
    completed_at: datetime | None
    project_id: int | None
    created_at: datetime
    updated_at: datetime
