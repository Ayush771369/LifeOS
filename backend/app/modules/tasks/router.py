"""FastAPI REST router for daily tasks."""

from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.tasks import service
from app.modules.tasks.schemas import (
    TaskCreate,
    TaskDueFilter,
    TaskPriority,
    TaskRead,
    TaskStatus,
    TaskUpdate,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskRead])
def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = None,
    project_id: int | None = None,
    unassigned: bool = False,
    due: TaskDueFilter | None = None,
    local_date: date | None = None,
    tz: str = "UTC",
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[TaskRead]:
    """List tasks with optional status, priority, project, and due filters."""
    return service.list_tasks(
        db=db,
        status=status_filter,
        priority=priority,
        project_id=project_id,
        unassigned=unassigned,
        due=due,
        local_date=local_date,
        tz=tz,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
) -> TaskRead:
    """Create a new daily task."""
    return service.create_task(db=db, data=payload)


@router.get("/{task_id}", response_model=TaskRead)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
) -> TaskRead:
    """Retrieve a single task by ID."""
    return service.get_task(db=db, task_id=task_id)


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
) -> TaskRead:
    """Partially update an existing task."""
    return service.update_task(db=db, task_id=task_id, data=payload)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a task permanently."""
    service.delete_task(db=db, task_id=task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
