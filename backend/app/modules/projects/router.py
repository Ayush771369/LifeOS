"""FastAPI REST router for projects."""

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.projects import service
from app.modules.projects.schemas import (
    ProjectCreate,
    ProjectRead,
    ProjectStatus,
    ProjectUpdate,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectRead])
def list_projects(
    status_filter: ProjectStatus | None = Query(default=None, alias="status"),
    include_archived: bool = False,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[ProjectRead]:
    """List projects with optional status filter and archive visibility."""
    return service.list_projects(
        db=db,
        status=status_filter,
        include_archived=include_archived,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
) -> ProjectRead:
    """Create a new project."""
    return service.create_project(db=db, data=payload)


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
) -> ProjectRead:
    """Retrieve a single project by ID."""
    return service.get_project(db=db, project_id=project_id)


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
) -> ProjectRead:
    """Partially update an existing project."""
    return service.update_project(db=db, project_id=project_id, data=payload)


@router.post("/{project_id}/archive", response_model=ProjectRead)
def archive_project(
    project_id: int,
    db: Session = Depends(get_db),
) -> ProjectRead:
    """Archive a project independently of its workflow status."""
    return service.archive_project(db=db, project_id=project_id)


@router.post("/{project_id}/unarchive", response_model=ProjectRead)
def unarchive_project(
    project_id: int,
    db: Session = Depends(get_db),
) -> ProjectRead:
    """Unarchive a previously archived project."""
    return service.unarchive_project(db=db, project_id=project_id)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a project permanently."""
    service.delete_project(db=db, project_id=project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
