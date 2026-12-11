"""Pydantic schemas for the dashboard aggregator."""

from datetime import date

from pydantic import BaseModel

from app.modules.projects.schemas import ProjectRead
from app.modules.tasks.schemas import TaskRead


class DashboardSummary(BaseModel):
    """Aggregated read-only snapshot for the LifeOS dashboard."""

    local_date: date
    tz: str
    todays_tasks: list[TaskRead]
    overdue_tasks: list[TaskRead]
    completed_today_tasks: list[TaskRead]
    completed_today_count: int
    total_completed_count: int
    active_projects: list[ProjectRead]
    active_projects_count: int
    total_learning_minutes: int
    total_learning_hours: float
    today_learning_minutes: int
