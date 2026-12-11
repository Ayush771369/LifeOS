"""UTC timestamp and IANA timezone boundary helpers."""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.exceptions import ValidationError


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def parse_timezone(tz_name: str) -> ZoneInfo:
    """Validate and return a `ZoneInfo` for an IANA timezone identifier."""
    cleaned = tz_name.strip() if isinstance(tz_name, str) else ""
    if not cleaned:
        raise ValidationError("Timezone identifier must not be empty.")
    try:
        return ZoneInfo(cleaned)
    except (ZoneInfoNotFoundError, ValueError, KeyError) as exc:
        raise ValidationError(f"Invalid IANA timezone identifier: '{tz_name}'.") from exc


def resolve_local_day_bounds(
    local_date: date | None = None,
    tz_name: str = "UTC",
) -> tuple[date, datetime, datetime]:
    """Compute the target local date and its UTC `[start, end)` bounds.

    When `local_date` is omitted, the current calendar date in `tz_name` is used.
    """
    tz = parse_timezone(tz_name)
    target_date = local_date if local_date is not None else datetime.now(tz).date()

    start_local = datetime.combine(target_date, time.min, tzinfo=tz)
    end_local = datetime.combine(target_date + timedelta(days=1), time.min, tzinfo=tz)

    return target_date, start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)
