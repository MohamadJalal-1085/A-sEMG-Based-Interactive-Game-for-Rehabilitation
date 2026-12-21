"""
Unit tests for pure Python progress calculation functions (no database).
"""

from datetime import datetime, timezone
from django.test import SimpleTestCase

from progress.calculations import (
    PROJECT_TIME_ZONE,
    activity_window_start,
    days_left_in_week,
    is_low_activity,
    progress_status,
    week_bounds,
)


class ProgressCalculationsTests(SimpleTestCase):
    """Tests for week bounds, days left, status rules, and low-activity window."""

    # -------------------------------------------------------------------------
    # week_bounds
    # -------------------------------------------------------------------------

    def test_week_bounds_wednesday_midday(self):
        """Wednesday midday returns Monday 00:00 to next Monday 00:00 in Istanbul."""
        now = datetime(2026, 12, 2, 12, 30, tzinfo=PROJECT_TIME_ZONE)  # Wednesday
        start, end = week_bounds(now)
        self.assertEqual(start, datetime(2026, 11, 30, 0, 0, tzinfo=PROJECT_TIME_ZONE))
        self.assertEqual(end, datetime(2026, 12, 7, 0, 0, tzinfo=PROJECT_TIME_ZONE))

    def test_week_bounds_monday_midnight_belongs_to_new_week(self):
        """Monday 00:00:00 belongs to the new week starting at that instant."""
        now = datetime(2026, 11, 30, 0, 0, tzinfo=PROJECT_TIME_ZONE)  # Monday
        start, end = week_bounds(now)
        self.assertEqual(start, datetime(2026, 11, 30, 0, 0, tzinfo=PROJECT_TIME_ZONE))
        self.assertEqual(end, datetime(2026, 12, 7, 0, 0, tzinfo=PROJECT_TIME_ZONE))

    def test_week_bounds_sunday_2359_belongs_to_old_week(self):
        """Sunday 23:59 belongs to the ending week."""
        now = datetime(2026, 12, 6, 23, 59, tzinfo=PROJECT_TIME_ZONE)  # Sunday
        start, end = week_bounds(now)
        self.assertEqual(start, datetime(2026, 11, 30, 0, 0, tzinfo=PROJECT_TIME_ZONE))
        self.assertEqual(end, datetime(2026, 12, 7, 0, 0, tzinfo=PROJECT_TIME_ZONE))

    def test_week_bounds_utc_sunday_night_is_istanbul_monday_morning(self):
        """Sunday 21:30 UTC is Monday 00:30 in Europe/Istanbul (new week)."""
        now_utc = datetime(2026, 11, 29, 21, 30, tzinfo=timezone.utc)  # Sunday UTC
        start, end = week_bounds(now_utc)
        self.assertEqual(start, datetime(2026, 11, 30, 0, 0, tzinfo=PROJECT_TIME_ZONE))
        self.assertEqual(end, datetime(2026, 12, 7, 0, 0, tzinfo=PROJECT_TIME_ZONE))

    # -------------------------------------------------------------------------
    # days_left_in_week
    # -------------------------------------------------------------------------

    def test_days_left_in_week(self):
        """Monday=6, Thursday=3, Sunday=0."""
        monday = datetime(2026, 11, 30, 10, 0, tzinfo=PROJECT_TIME_ZONE)
        thursday = datetime(2026, 12, 3, 10, 0, tzinfo=PROJECT_TIME_ZONE)
        sunday = datetime(2026, 12, 6, 10, 0, tzinfo=PROJECT_TIME_ZONE)

        self.assertEqual(days_left_in_week(monday), 6)
        self.assertEqual(days_left_in_week(thursday), 3)
        self.assertEqual(days_left_in_week(sunday), 0)

    # -------------------------------------------------------------------------
    # progress_status
    # -------------------------------------------------------------------------

    def test_progress_status_planned_3(self):
        """Verify status across the week for planned=3."""
        # Monday (days_left=6), done=0 -> on_track
        self.assertEqual(progress_status(3, 0, 6), "on_track")
        # Friday (days_left=2), done=0 -> on_track
        self.assertEqual(progress_status(3, 0, 2), "on_track")
        # Saturday (days_left=1), done=0 -> behind
        self.assertEqual(progress_status(3, 0, 1), "behind")
        # Saturday (days_left=1), done=1 -> on_track
        self.assertEqual(progress_status(3, 1, 1), "on_track")
        # Sunday (days_left=0), done=1 -> behind
        self.assertEqual(progress_status(3, 1, 0), "behind")
        # Sunday (days_left=0), done=2 -> on_track
        self.assertEqual(progress_status(3, 2, 0), "on_track")
        # Any day, done=3 -> complete
        self.assertEqual(progress_status(3, 3, 6), "complete")
        self.assertEqual(progress_status(3, 3, 0), "complete")

    def test_progress_status_planned_7_and_14(self):
        """Verify planned=7 and planned=14 (documents the 1-session-per-day limit)."""
        # Planned 7: Monday done=0 -> on_track; Tuesday done=0 -> behind
        self.assertEqual(progress_status(7, 0, 6), "on_track")
        self.assertEqual(progress_status(7, 0, 5), "behind")
        # Planned 14: Monday done=0 -> behind (known limit)
        self.assertEqual(progress_status(14, 0, 6), "behind")

    # -------------------------------------------------------------------------
    # activity_window_start and is_low_activity
    # -------------------------------------------------------------------------

    def test_activity_window_start(self):
        """Window start is 00:00 local time two calendar days ago."""
        now = datetime(2026, 12, 3, 15, 45, tzinfo=PROJECT_TIME_ZONE)
        expected = datetime(2026, 12, 1, 0, 0, tzinfo=PROJECT_TIME_ZONE)
        self.assertEqual(activity_window_start(now), expected)

    def test_is_low_activity_with_sessions_and_new_patients(self):
        """Checks 3-day calendar window for both sessions and newly assigned patients."""
        now = datetime(2026, 12, 4, 14, 0, tzinfo=PROJECT_TIME_ZONE)
        assigned_recent = datetime(2026, 12, 3, 10, 0, tzinfo=PROJECT_TIME_ZONE)  # 1 day ago
        assigned_old = datetime(2026, 11, 29, 10, 0, tzinfo=PROJECT_TIME_ZONE)    # 5 days ago

        # Last session today -> False
        today_session = datetime(2026, 12, 4, 9, 0, tzinfo=PROJECT_TIME_ZONE)
        self.assertFalse(is_low_activity(today_session, assigned_old, now))

        # Last session two days ago (Dec 2 00:00+) -> False
        two_days_ago = datetime(2026, 12, 2, 10, 0, tzinfo=PROJECT_TIME_ZONE)
        self.assertFalse(is_low_activity(two_days_ago, assigned_old, now))

        # Last session three days ago (Dec 1 23:59, before window start Dec 2 00:00) -> True
        three_days_ago = datetime(2026, 12, 1, 23, 59, tzinfo=PROJECT_TIME_ZONE)
        self.assertTrue(is_low_activity(three_days_ago, assigned_old, now))

        # No session and assigned 1 day ago -> False
        self.assertFalse(is_low_activity(None, assigned_recent, now))

        # No session and assigned 5 days ago -> True
        self.assertTrue(is_low_activity(None, assigned_old, now))
