"""FastAPI REST router for learning sessions and totals."""

from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.learning import service
from app.modules.learning.schemas import (
    LearningSessionCreate,
    LearningSessionRead,
    LearningSessionUpdate,
    LearningSummary,
)

router = APIRouter(prefix="/learning-sessions", tags=["learning"])


@router.get("", response_model=list[LearningSessionRead])
def list_learning_sessions(
    topic: str | None = None,
    project_id: int | None = None,
    unassigned: bool = False,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[LearningSessionRead]:
    """List learning sessions with optional topic, project, and date-range filters."""
    return service.list_learning_sessions(
        db=db,
        topic=topic,
        project_id=project_id,
        unassigned=unassigned,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        offset=offset,
    )


@router.get("/summary", response_model=LearningSummary)
def get_learning_summary(
    topic: str | None = None,
    project_id: int | None = None,
    unassigned: bool = False,
    from_date: date | None = None,
    to_date: date | None = None,
    db: Session = Depends(get_db),
) -> LearningSummary:
    """Return total learning sessions, minutes, and hours."""
    return service.get_learning_summary(
        db=db,
        topic=topic,
        project_id=project_id,
        unassigned=unassigned,
        from_date=from_date,
        to_date=to_date,
    )


@router.post("", response_model=LearningSessionRead, status_code=status.HTTP_201_CREATED)
def create_learning_session(
    payload: LearningSessionCreate,
    tz: str = "UTC",
    db: Session = Depends(get_db),
) -> LearningSessionRead:
    """Log a new learning session."""
    return service.create_learning_session(db=db, data=payload, tz=tz)


@router.get("/{session_id}", response_model=LearningSessionRead)
def get_learning_session(
    session_id: int,
    db: Session = Depends(get_db),
) -> LearningSessionRead:
    """Retrieve a single learning session by ID."""
    return service.get_learning_session(db=db, session_id=session_id)


@router.patch("/{session_id}", response_model=LearningSessionRead)
def update_learning_session(
    session_id: int,
    payload: LearningSessionUpdate,
    db: Session = Depends(get_db),
) -> LearningSessionRead:
    """Partially update an existing learning session."""
    return service.update_learning_session(db=db, session_id=session_id, data=payload)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_learning_session(
    session_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a learning session permanently."""
    service.delete_learning_session(db=db, session_id=session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
