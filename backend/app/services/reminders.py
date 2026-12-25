from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta, timezone


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def advance_due_date(current_due: datetime, cadence: str, from_now: datetime | None = None) -> datetime:
    """Deterministically advance a recurring reminder's next due date."""
    base = ensure_utc(from_now or datetime.now(timezone.utc))
    due = ensure_utc(current_due)
    # When completed late, count from today but keep the time of day the user chose.
    anchor = due if cadence == "once" or due >= base else base.replace(
        hour=due.hour, minute=due.minute, second=due.second, microsecond=due.microsecond
    )

    if cadence == "daily":
        return anchor + timedelta(days=1)
    if cadence == "weekly":
        return anchor + timedelta(weeks=1)
    if cadence == "biweekly":
        return anchor + timedelta(weeks=2)
    if cadence == "monthly":
        return _add_months(anchor, 1)
    if cadence == "quarterly":
        return _add_months(anchor, 3)
    if cadence == "yearly":
        return _add_months(anchor, 12)
    return ensure_utc(current_due)


def _add_months(dt: datetime, months: int) -> datetime:
    total = dt.month - 1 + months
    year = dt.year + total // 12
    month = total % 12 + 1
    day = min(dt.day, calendar.monthrange(year, month)[1])
    return dt.replace(year=year, month=month, day=day)


def compute_reminder_flags(next_due_at: datetime, is_paused: bool, now: datetime | None = None) -> tuple[bool, bool]:
    """Return (is_due, is_overdue)."""
    if is_paused:
        return False, False
    ref = ensure_utc(now or datetime.now(timezone.utc))
    due = ensure_utc(next_due_at)
    is_overdue = due < ref - timedelta(hours=1)
    is_due = due <= ref + timedelta(hours=24)
    return is_due, is_overdue


def days_until_date(target_date: date, is_recurring_yearly: bool, today: date | None = None) -> int:
    ref = today or datetime.now(timezone.utc).date()
    if not is_recurring_yearly:
        return (target_date - ref).days
    try:
        candidate = target_date.replace(year=ref.year)
    except ValueError:
        candidate = date(ref.year, 2, 28)
    if candidate < ref:
        try:
            candidate = target_date.replace(year=ref.year + 1)
        except ValueError:
            candidate = date(ref.year + 1, 2, 28)
    return (candidate - ref).days
