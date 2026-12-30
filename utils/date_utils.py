"""Timezone-aware date utilities using ZoneInfo."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def get_zoneinfo(tz_name: str = "Asia/Colombo") -> ZoneInfo:
    """Resolve a ZoneInfo instance safely, falling back to UTC if unavailable."""
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def now_in_tz(tz_name: str = "Asia/Colombo") -> datetime:
    """Return current timezone-aware datetime."""
    return datetime.now(get_zoneinfo(tz_name))


def today_in_tz(tz_name: str = "Asia/Colombo", override_iso: Optional[str] = None) -> date:
    """Return current local date in configured timezone.

    Supports an optional ISO override string (e.g. from APP_TODAY_OVERRIDE)
    strictly for local testing and previewing unlock dates.
    """
    if override_iso:
        try:
            return date.fromisoformat(override_iso.strip())
        except ValueError:
            pass
    return now_in_tz(tz_name).date()


def utc_now() -> datetime:
    """Return naive UTC datetime for consistent SQLite/PostgreSQL timestamps."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_iso_date(value: str) -> Optional[date]:
    """Parse an ISO YYYY-MM-DD date string safely."""
    try:
        return date.fromisoformat(value.strip())
    except (ValueError, AttributeError):
        return None


def format_display_date(value: date | datetime) -> str:
    """Format dates gently, e.g. '15 January 2027'."""
    return f"{value.day} {value.strftime('%B %Y')}"


def format_long_date(value: date) -> str:
    """Format full weekday + date, e.g. 'Friday, 1 January 2027'."""
    return f"{value.strftime('%A')}, {value.day} {value.strftime('%B %Y')}"


def days_until(target: date, reference: date) -> int:
    """Return signed days remaining until target date."""
    return (target - reference).days


def is_unlocked(unlock_date: date, reference: date) -> bool:
    """Server-side date comparison for sealed letters and time capsules."""
    return reference >= unlock_date
