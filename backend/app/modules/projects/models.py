"""SQLAlchemy ORM model for projects."""

from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime
from app.core.time import utc_now


class Project(Base):
    """Represents a multi-step project with status, optional deadline, and archiving."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __table_args__ = (
        CheckConstraint(
            "length(trim(name)) > 0 AND length(name) <= 150",
            name="ck_projects_name_nonempty",
        ),
        CheckConstraint(
            "description IS NULL OR length(trim(description)) > 0",
            name="ck_projects_description_nonempty",
        ),
        CheckConstraint(
            "status IN ('planned', 'active', 'paused', 'completed')",
            name="ck_projects_valid_status",
        ),
        Index("ix_projects_status_deadline", "status", "deadline"),
        Index("ix_projects_archived_at", "archived_at"),
        Index("ix_projects_deadline", "deadline", sqlite_where=text("deadline IS NOT NULL")),
    )
