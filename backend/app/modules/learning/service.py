"""Service layer for learning sessions and duration aggregations."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.core.time import resolve_local_day_bounds, utc_now
from app.modules.learning.models import LearningSession
from app.modules.learning.schemas import (
    LearningSessionCreate,
    LearningSessionUpdate,
    LearningSummary,
)
from app.modules.projects.service import ensure_linkable_project


def _apply_filters(
    stmt: object,
    topic: str | None = None,
    project_id: int | None = None,
    unassigned: bool = False,
    from_date: date | None = None,
    to_date: date | None = None,
) -> object:
    if unassigned and project_id is not None:
        raise ValidationError("Cannot filter by both 'project_id' and 'unassigned=true'.")
    if from_date is not None and to_date is not None and from_date > to_date:
        raise ValidationError("'from_date' must be on or before 'to_date'.")

    if topic is not None and topic.strip():
        stmt = stmt.where(LearningSession.topic == topic.strip())  # type: ignore[attr-defined]
    if unassigned:
        stmt = stmt.where(LearningSession.project_id.is_(None))  # type: ignore[attr-defined]
    elif project_id is not None:
        stmt = stmt.where(LearningSession.project_id == project_id)  # type: ignore[attr-defined]
    if from_date is not None:
        stmt = stmt.where(LearningSession.session_date >= from_date)  # type: ignore[attr-defined]
    if to_date is not None:
        stmt = stmt.where(LearningSession.session_date <= to_date)  # type: ignore[attr-defined]
    return stmt


def get_learning_session(db: Session, session_id: int) -> LearningSession:
    """Return a learning session by ID or raise `NotFoundError`."""
    entry = db.get(LearningSession, session_id)
    if entry is None:
        raise NotFoundError(f"Learning session {session_id} not found.")
    return entry


def list_learning_sessions(
    db: Session,
    topic: str | None = None,
    project_id: int | None = None,
    unassigned: bool = False,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[LearningSession]:
    """List learning sessions ordered newest study date first."""
    stmt = _apply_filters(
        select(LearningSession),
        topic=topic,
        project_id=project_id,
        unassigned=unassigned,
        from_date=from_date,
        to_date=to_date,
    )
    stmt = (
        stmt.order_by(  # type: ignore[attr-defined]
            LearningSession.session_date.desc(),
            LearningSession.created_at.desc(),
            LearningSession.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


def get_learning_summary(
    db: Session,
    topic: str | None = None,
    project_id: int | None = None,
    unassigned: bool = False,
    from_date: date | None = None,
    to_date: date | None = None,
) -> LearningSummary:
    """Return SQL-aggregated total sessions, minutes, and hours."""
    stmt = _apply_filters(
        select(
            func.count(LearningSession.id),
            func.coalesce(func.sum(LearningSession.duration_minutes), 0),
        ),
        topic=topic,
        project_id=project_id,
        unassigned=unassigned,
        from_date=from_date,
        to_date=to_date,
    )
    total_sessions, total_minutes = db.execute(stmt).one()  # type: ignore[arg-type]
    minutes_int = int(total_minutes or 0)
    return LearningSummary(
        total_sessions=int(total_sessions or 0),
        total_minutes=minutes_int,
        total_hours=round(minutes_int / 60, 2),
    )


def create_learning_session(
    db: Session,
    data: LearningSessionCreate,
    tz: str = "UTC",
) -> LearningSession:
    """Create and persist a learning session, validating any linked project."""
    if data.project_id is not None:
        ensure_linkable_project(db, data.project_id)

    resolved_date = data.session_date
    if resolved_date is None:
        resolved_date, _, _ = resolve_local_day_bounds(local_date=None, tz_name=tz)

    now = utc_now()
    entry = LearningSession(
        topic=data.topic,
        duration_minutes=data.duration_minutes,
        notes=data.notes,
        session_date=resolved_date,
        project_id=data.project_id,
        created_at=now,
        updated_at=now,
    )
    db.add(entry)
    db.flush()
    db.refresh(entry)
    return entry


def update_learning_session(
    db: Session,
    session_id: int,
    data: LearningSessionUpdate,
) -> LearningSession:
    """Partially update a learning session."""
    entry = get_learning_session(db, session_id)
    updates = data.model_dump(exclude_unset=True)
    if not updates:
        return entry

    if (
        "project_id" in updates
        and updates["project_id"] is not None
        and updates["project_id"] != entry.project_id
    ):
        ensure_linkable_project(db, updates["project_id"])

    for field, value in updates.items():
        setattr(entry, field, value)
    entry.updated_at = utc_now()

    db.flush()
    db.refresh(entry)
    return entry


def delete_learning_session(db: Session, session_id: int) -> None:
    """Permanently delete a learning session."""
    entry = get_learning_session(db, session_id)
    db.delete(entry)
    db.flush()
