"""SQLAlchemy ORM model for daily tasks."""

from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime
from app.core.time import utc_now


class Task(Base):
    """Represents a daily task with priority, due date, workflow status, and optional project link."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="todo")
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="medium")
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    project_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __table_args__ = (
        CheckConstraint(
            "length(trim(title)) > 0 AND length(title) <= 200",
            name="ck_tasks_title_nonempty",
        ),
        CheckConstraint(
            "description IS NULL OR length(trim(description)) > 0",
            name="ck_tasks_description_nonempty",
        ),
        CheckConstraint(
            "status IN ('todo', 'in_progress', 'done')",
            name="ck_tasks_valid_status",
        ),
        CheckConstraint(
            "priority IN ('low', 'medium', 'high')",
            name="ck_tasks_valid_priority",
        ),
        CheckConstraint(
            "(status = 'done' AND completed_at IS NOT NULL) "
            "OR (status != 'done' AND completed_at IS NULL)",
            name="ck_tasks_completed_at_invariant",
        ),
        Index("ix_tasks_status_due_date", "status", "due_date"),
        Index("ix_tasks_project_status", "project_id", "status"),
        Index("ix_tasks_completed_at", "completed_at", sqlite_where=text("completed_at IS NOT NULL")),
    )
