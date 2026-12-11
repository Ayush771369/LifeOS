"""FastAPI REST router for the dashboard summary."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.dashboard import service
from app.modules.dashboard.schemas import DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardSummary)
def get_dashboard(
    local_date: date | None = None,
    tz: str = "UTC",
    db: Session = Depends(get_db),
) -> DashboardSummary:
    """Return aggregated dashboard data for the given local calendar date and timezone."""
    return service.get_dashboard_summary(db=db, local_date=local_date, tz=tz)
