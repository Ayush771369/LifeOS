"""Service layer for daily task CRUD, filtering, and completion invariants."""

from datetime import date, datetime

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.core.time import resolve_local_day_bounds, utc_now
from app.modules.projects.service import ensure_linkable_project
from app.modules.tasks.models import Task
from app.modules.tasks.schemas import (
    TaskCreate,
    TaskDueFilter,
    TaskPriority,
    TaskStatus,
    TaskUpdate,
)


def get_task(db: Session, task_id: int) -> Task:
    """Return a task by ID or raise `NotFoundError`."""
    task = db.get(Task, task_id)
    if task is None:
        raise NotFoundError(f"Task {task_id} not found.")
    return task


def list_tasks(
    db: Session,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    project_id: int | None = None,
    unassigned: bool = False,
    due: TaskDueFilter | None = None,
    local_date: date | None = None,
    tz: str = "UTC",
    limit: int = 100,
    offset: int = 0,
) -> list[Task]:
    """List tasks with optional status, priority, project, and due-date filters."""
    if unassigned and project_id is not None:
        raise ValidationError("Cannot filter by both 'project_id' and 'unassigned=true'.")

    target_date, _, _ = resolve_local_day_bounds(local_date=local_date, tz_name=tz)

    stmt = select(Task)
    if status is not None:
        stmt = stmt.where(Task.status == status)
    if priority is not None:
        stmt = stmt.where(Task.priority == priority)
    if unassigned:
        stmt = stmt.where(Task.project_id.is_(None))
    elif project_id is not None:
        stmt = stmt.where(Task.project_id == project_id)

    if due == "today":
        stmt = stmt.where(Task.due_date == target_date)
    elif due == "overdue":
        stmt = stmt.where(Task.due_date < target_date, Task.status != "done")

    priority_rank = case(
        {"high": 0, "medium": 1, "low": 2},
        value=Task.priority,
        else_=3,
    )
    stmt = (
        stmt.order_by(
            Task.status == "done",
            Task.due_date.is_(None),
            Task.due_date.asc(),
            priority_rank.asc(),
            Task.created_at.desc(),
            Task.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


def create_task(db: Session, data: TaskCreate) -> Task:
    """Create and persist a new task, validating any linked project."""
    if data.project_id is not None:
        ensure_linkable_project(db, data.project_id)

    now = utc_now()
    task = Task(
        title=data.title,
        description=data.description,
        status=data.status,
        priority=data.priority,
        due_date=data.due_date,
        completed_at=now if data.status == "done" else None,
        project_id=data.project_id,
        created_at=now,
        updated_at=now,
    )
    db.add(task)
    db.flush()
    db.refresh(task)
    return task


def update_task(db: Session, task_id: int, data: TaskUpdate) -> Task:
    """Partially update a task while preserving the `completed_at` invariant."""
    task = get_task(db, task_id)
    updates = data.model_dump(exclude_unset=True)
    if not updates:
        return task

    if (
        "project_id" in updates
        and updates["project_id"] is not None
        and updates["project_id"] != task.project_id
    ):
        ensure_linkable_project(db, updates["project_id"])

    now = utc_now()
    if "status" in updates:
        new_status = updates["status"]
        if new_status == "done" and task.status != "done":
            task.completed_at = now
        elif new_status != "done":
            task.completed_at = None

    for field, value in updates.items():
        setattr(task, field, value)
    task.updated_at = now

    db.flush()
    db.refresh(task)
    return task


def delete_task(db: Session, task_id: int) -> None:
    """Permanently delete a task."""
    task = get_task(db, task_id)
    db.delete(task)
    db.flush()


def _priority_rank():
    return case({"high": 0, "medium": 1, "low": 2}, value=Task.priority, else_=3)


def list_open_tasks_due_on(db: Session, target_date: date) -> list[Task]:
    """Return incomplete tasks due on `target_date` ordered by priority."""
    stmt = (
        select(Task)
        .where(Task.due_date == target_date, Task.status != "done")
        .order_by(_priority_rank().asc(), Task.created_at.desc(), Task.id.desc())
    )
    return list(db.scalars(stmt).all())


def list_overdue_tasks(db: Session, target_date: date) -> list[Task]:
    """Return incomplete tasks due before `target_date` ordered oldest due date first."""
    stmt = (
        select(Task)
        .where(Task.due_date < target_date, Task.status != "done")
        .order_by(Task.due_date.asc(), _priority_rank().asc(), Task.id.desc())
    )
    return list(db.scalars(stmt).all())


def list_completed_tasks_in_window(
    db: Session,
    start_utc: datetime,
    end_utc: datetime,
) -> list[Task]:
    """Return tasks completed within `[start_utc, end_utc)` ordered most recent first."""
    stmt = (
        select(Task)
        .where(
            Task.completed_at.is_not(None),
            Task.completed_at >= start_utc,
            Task.completed_at < end_utc,
        )
        .order_by(Task.completed_at.desc(), Task.id.desc())
    )
    return list(db.scalars(stmt).all())


def count_completed_tasks_total(db: Session) -> int:
    """Return total count of completed tasks across all dates."""
    stmt = select(func.count(Task.id)).where(Task.status == "done")
    return int(db.execute(stmt).scalar_one() or 0)
