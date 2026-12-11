"""Read-only aggregator service combining tasks, projects, and learning summaries."""

from datetime import date

from sqlalchemy.orm import Session

from app.core.time import resolve_local_day_bounds
from app.modules.dashboard.schemas import DashboardSummary
from app.modules.learning import service as learning_service
from app.modules.projects import service as projects_service
from app.modules.tasks import service as tasks_service


def get_dashboard_summary(
    db: Session,
    local_date: date | None = None,
    tz: str = "UTC",
) -> DashboardSummary:
    """Aggregate today's tasks, completed counts, active projects, and learning hours."""
    target_date, start_utc, end_utc = resolve_local_day_bounds(local_date=local_date, tz_name=tz)

    todays_tasks = tasks_service.list_open_tasks_due_on(db, target_date)
    overdue_tasks = tasks_service.list_overdue_tasks(db, target_date)
    completed_today = tasks_service.list_completed_tasks_in_window(db, start_utc, end_utc)
    total_completed_count = tasks_service.count_completed_tasks_total(db)

    active_projects = projects_service.list_projects(
        db,
        status="active",
        include_archived=False,
        limit=50,
    )
    active_projects_count = projects_service.count_active_projects(db)

    learning_total = learning_service.get_learning_summary(db)
    learning_today = learning_service.get_learning_summary(
        db,
        from_date=target_date,
        to_date=target_date,
    )

    return DashboardSummary(
        local_date=target_date,
        tz=tz.strip(),
        todays_tasks=todays_tasks,
        overdue_tasks=overdue_tasks,
        completed_today_tasks=completed_today,
        completed_today_count=len(completed_today),
        total_completed_count=total_completed_count,
        active_projects=active_projects,
        active_projects_count=active_projects_count,
        total_learning_minutes=learning_total.total_minutes,
        total_learning_hours=learning_total.total_hours,
        today_learning_minutes=learning_today.total_minutes,
    )
