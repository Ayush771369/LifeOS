"""SQLAlchemy ORM model for learning sessions."""

from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime
from app.core.time import utc_now


class LearningSession(Base):
    """Represents a logged study or learning session."""

    __tablename__ = "learning_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic: Mapped[str] = mapped_column(String(150, collation="NOCASE"), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    session_date: Mapped[date] = mapped_column(Date, nullable=False)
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
            "length(trim(topic)) > 0 AND length(topic) <= 150",
            name="ck_learning_topic_nonempty",
        ),
        CheckConstraint(
            "duration_minutes > 0 AND duration_minutes <= 1440",
            name="ck_learning_duration_range",
        ),
        CheckConstraint(
            "notes IS NULL OR length(trim(notes)) > 0",
            name="ck_learning_notes_nonempty",
        ),
        Index("ix_learning_session_date", "session_date"),
        Index("ix_learning_topic", "topic"),
        Index("ix_learning_project_date", "project_id", "session_date"),
    )
