"""Service layer for project CRUD, archiving, and cross-module lookups."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.core.time import utc_now
from app.modules.projects.models import Project
from app.modules.projects.schemas import ProjectCreate, ProjectStatus, ProjectUpdate


def get_project(db: Session, project_id: int) -> Project:
    """Return a project by ID or raise `NotFoundError`."""
    project = db.get(Project, project_id)
    if project is None:
        raise NotFoundError(f"Project {project_id} not found.")
    return project


def ensure_linkable_project(db: Session, project_id: int) -> Project:
    """Verify a project exists and is not archived before linking items to it."""
    project = get_project(db, project_id)
    if project.archived_at is not None:
        raise ConflictError(f"Cannot link items to archived project {project_id}.")
    return project


def list_projects(
    db: Session,
    status: ProjectStatus | None = None,
    include_archived: bool = False,
    limit: int = 100,
    offset: int = 0,
) -> list[Project]:
    """List projects ordered by nearest deadline, then most recently created."""
    stmt = select(Project)
    if not include_archived:
        stmt = stmt.where(Project.archived_at.is_(None))
    if status is not None:
        stmt = stmt.where(Project.status == status)

    stmt = (
        stmt.order_by(
            Project.archived_at.is_not(None),
            Project.deadline.is_(None),
            Project.deadline.asc(),
            Project.created_at.desc(),
            Project.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


def create_project(db: Session, data: ProjectCreate) -> Project:
    """Create and persist a new project."""
    now = utc_now()
    project = Project(
        name=data.name,
        description=data.description,
        status=data.status,
        deadline=data.deadline,
        archived_at=None,
        created_at=now,
        updated_at=now,
    )
    db.add(project)
    db.flush()
    db.refresh(project)
    return project


def update_project(db: Session, project_id: int, data: ProjectUpdate) -> Project:
    """Partially update a project using explicitly provided fields."""
    project = get_project(db, project_id)
    updates = data.model_dump(exclude_unset=True)
    if not updates:
        return project

    for field, value in updates.items():
        setattr(project, field, value)
    project.updated_at = utc_now()

    db.flush()
    db.refresh(project)
    return project


def archive_project(db: Session, project_id: int) -> Project:
    """Archive a project independently of its status."""
    project = get_project(db, project_id)
    if project.archived_at is not None:
        raise ConflictError(f"Project {project_id} is already archived.")

    now = utc_now()
    project.archived_at = now
    project.updated_at = now
    db.flush()
    db.refresh(project)
    return project


def unarchive_project(db: Session, project_id: int) -> Project:
    """Restore an archived project while preserving its status."""
    project = get_project(db, project_id)
    if project.archived_at is None:
        raise ConflictError(f"Project {project_id} is not archived.")

    project.archived_at = None
    project.updated_at = utc_now()
    db.flush()
    db.refresh(project)
    return project


def delete_project(db: Session, project_id: int) -> None:
    """Permanently delete a project."""
    project = get_project(db, project_id)
    db.delete(project)
    db.flush()


def count_active_projects(db: Session) -> int:
    """Return total count of active, unarchived projects."""
    stmt = select(func.count(Project.id)).where(
        Project.status == "active",
        Project.archived_at.is_(None),
    )
    return int(db.execute(stmt).scalar_one() or 0)
