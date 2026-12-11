"""Tests for UTC helpers and IANA timezone local-day boundary calculations."""

from datetime import date, datetime, timezone

import pytest

from app.core.exceptions import ValidationError
from app.core.time import parse_timezone, resolve_local_day_bounds, utc_now


def test_utc_now_is_timezone_aware_utc() -> None:
    now = utc_now()
    assert now.tzinfo == timezone.utc


def test_resolve_local_day_bounds_utc() -> None:
    target, start_utc, end_utc = resolve_local_day_bounds(date(2026, 12, 8), "UTC")

    assert target == date(2026, 12, 8)
    assert start_utc == datetime(2026, 12, 8, 0, 0, 0, tzinfo=timezone.utc)
    assert end_utc == datetime(2026, 12, 9, 0, 0, 0, tzinfo=timezone.utc)


def test_resolve_local_day_bounds_asia_kolkata() -> None:
    target, start_utc, end_utc = resolve_local_day_bounds(date(2026, 12, 8), "Asia/Kolkata")

    assert target == date(2026, 12, 8)
    assert start_utc == datetime(2026, 12, 7, 18, 30, 0, tzinfo=timezone.utc)
    assert end_utc == datetime(2026, 12, 8, 18, 30, 0, tzinfo=timezone.utc)

    # Verify half-open [start_utc, end_utc) membership around midnight IST
    before_midnight_ist = datetime(2026, 12, 7, 18, 29, 59, tzinfo=timezone.utc)
    at_midnight_ist = datetime(2026, 12, 7, 18, 30, 0, tzinfo=timezone.utc)
    last_second_ist = datetime(2026, 12, 8, 18, 29, 59, tzinfo=timezone.utc)
    next_midnight_ist = datetime(2026, 12, 8, 18, 30, 0, tzinfo=timezone.utc)

    assert not (start_utc <= before_midnight_ist < end_utc)
    assert start_utc <= at_midnight_ist < end_utc
    assert start_utc <= last_second_ist < end_utc
    assert not (start_utc <= next_midnight_ist < end_utc)


def test_resolve_local_day_bounds_handles_dst_transitions() -> None:
    # 2026-03-08 is US spring-forward day (23 hours in America/New_York)
    _, spring_start, spring_end = resolve_local_day_bounds(date(2026, 3, 8), "America/New_York")
    assert (spring_end - spring_start).total_seconds() == 23 * 3600

    # 2026-11-01 is US fall-back day (25 hours in America/New_York)
    _, fall_start, fall_end = resolve_local_day_bounds(date(2026, 11, 1), "America/New_York")
    assert (fall_end - fall_start).total_seconds() == 25 * 3600


def test_resolve_local_day_bounds_defaults_local_date_in_given_tz() -> None:
    target, start_utc, end_utc = resolve_local_day_bounds(None, "Asia/Kolkata")
    assert isinstance(target, date)
    assert (end_utc - start_utc).total_seconds() == 24 * 3600


@pytest.mark.parametrize("bad_tz", ["", "   ", "Mars/Olympus", "IST_INVALID"])
def test_invalid_timezone_raises_validation_error(bad_tz: str) -> None:
    with pytest.raises(ValidationError, match="(?i)timezone"):
        parse_timezone(bad_tz)

    with pytest.raises(ValidationError, match="(?i)timezone"):
        resolve_local_day_bounds(date(2026, 12, 8), bad_tz)
