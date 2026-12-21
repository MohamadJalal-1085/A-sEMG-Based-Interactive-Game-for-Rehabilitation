"""
Pure Python progress calculation functions (SDD 3.2, RAD UC-07).

This module has no database access and never calls timezone.now() directly;
all functions take `now` as an aware datetime parameter for testability.
"""

from datetime import timedelta
from zoneinfo import ZoneInfo

# The project operates in Europe/Istanbul; Turkey has no daylight saving time.
PROJECT_TIME_ZONE = ZoneInfo("Europe/Istanbul")


def week_bounds(now):
    """
    Convert `now` (aware datetime) to PROJECT_TIME_ZONE and return
    (week_start, next_week_start).

    The week starts on Monday 00:00 (inclusive) and ends on the next
    Monday 00:00 (exclusive).
    """
    local_now = now.astimezone(PROJECT_TIME_ZONE)
    today_start = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=local_now.weekday())
    next_week_start = week_start + timedelta(days=7)
    return week_start, next_week_start


def days_left_in_week(now):
    """
    Return the number of days left AFTER today in the current week.

    Uses local weekday in PROJECT_TIME_ZONE (Monday=0 .. Sunday=6),
    so Monday returns 6 and Sunday returns 0.
    """
    local_now = now.astimezone(PROJECT_TIME_ZONE)
    return 6 - local_now.weekday()


def progress_status(planned, done, days_left):
    """
    Compute weekly adherence status assuming at most one session per day:
    - "complete" if done >= planned
    - "on_track" if remaining sessions (planned - done) <= days_left + 1
    - "behind" otherwise
    """
    if done >= planned:
        return "complete"
    if (planned - done) <= days_left + 1:
        return "on_track"
    return "behind"


def activity_window_start(now):
    """
    Return the start of today (00:00 in PROJECT_TIME_ZONE) minus 2 days.

    Today and the two previous calendar days count as recent activity.
    """
    local_now = now.astimezone(PROJECT_TIME_ZONE)
    today_start = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    return today_start - timedelta(days=2)


def is_low_activity(last_session, assigned_at, now):
    """
    Return True if the patient has had no activity within the recent window.

    For a newly assigned patient with no sessions yet, `assigned_at` is used
    as the reference so they are not flagged immediately after registration.
    """
    reference = last_session if last_session is not None else assigned_at
    return reference < activity_window_start(now)
