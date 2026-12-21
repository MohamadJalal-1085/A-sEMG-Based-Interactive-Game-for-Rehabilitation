"""
Serializers and strict input validators for SessionAPI (POST /api/sessions/).
"""

from datetime import datetime, timedelta, timezone as dt_timezone
import math
import re
import uuid

from django.utils import timezone
from rest_framework import serializers

from progress.calculations import PROJECT_TIME_ZONE


DEFAULT_HISTORY_LIMIT = 100
MAX_HISTORY_LIMIT = 500
DATE_YYYY_MM_DD_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_history_query_params(query_params, allow_date_range=False):
    """
    Validate optional `limit` (and optionally `from`/`to` dates in YYYY-MM-DD
    counted in Europe/Istanbul).
    Returns (cleaned_dict, errors_dict).
    """
    errors = {}
    limit = DEFAULT_HISTORY_LIMIT

    raw_limit = query_params.get("limit")
    if raw_limit is not None:
        if not raw_limit.isascii() or not raw_limit.isdigit():
            errors["limit"] = f"limit must be a whole number from 1 to {MAX_HISTORY_LIMIT}."
        else:
            parsed_limit = int(raw_limit)
            if parsed_limit < 1 or parsed_limit > MAX_HISTORY_LIMIT:
                errors["limit"] = f"limit must be a whole number from 1 to {MAX_HISTORY_LIMIT}."
            else:
                limit = parsed_limit

    start_dt = None
    end_dt = None

    if allow_date_range:
        from_date = None
        to_date = None

        raw_from = query_params.get("from")
        if raw_from is not None:
            if not DATE_YYYY_MM_DD_RE.match(raw_from):
                errors["from"] = "from must be a valid date in YYYY-MM-DD format."
            else:
                try:
                    from_date = datetime.strptime(raw_from, "%Y-%m-%d").date()
                except ValueError:
                    errors["from"] = "from must be a valid date in YYYY-MM-DD format."

        raw_to = query_params.get("to")
        if raw_to is not None:
            if not DATE_YYYY_MM_DD_RE.match(raw_to):
                errors["to"] = "to must be a valid date in YYYY-MM-DD format."
            else:
                try:
                    to_date = datetime.strptime(raw_to, "%Y-%m-%d").date()
                except ValueError:
                    errors["to"] = "to must be a valid date in YYYY-MM-DD format."

        if from_date is not None and to_date is not None and from_date > to_date:
            errors["from"] = "from date cannot be later than to date."

        if not errors:
            if from_date is not None:
                start_dt = datetime(
                    from_date.year, from_date.month, from_date.day, 0, 0, 0, tzinfo=PROJECT_TIME_ZONE
                )
            if to_date is not None:
                # Inclusive end date: < midnight of the next day in Europe/Istanbul.
                end_dt = datetime(
                    to_date.year, to_date.month, to_date.day, 0, 0, 0, tzinfo=PROJECT_TIME_ZONE
                ) + timedelta(days=1)

    return {"limit": limit, "start_dt": start_dt, "end_dt": end_dt}, errors


UUID_HYPHEN_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
ISO_DATETIME_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})$"
)


def parse_iso_utc_datetime(value):
    """
    Parse an ISO 8601 timestamp with a required time zone and 0..7 fractional digits.
    Returns an aware datetime converted to UTC, or raises ValidationError.
    """
    if not isinstance(value, str):
        raise serializers.ValidationError("date_time must be an ISO 8601 string.")

    match = ISO_DATETIME_RE.match(value)
    if not match:
        raise serializers.ValidationError(
            "date_time must be a valid ISO 8601 timestamp with a time zone."
        )

    base_part, frac_part, tz_part = match.groups()

    if frac_part is not None:
        if len(frac_part) > 7:
            raise serializers.ValidationError(
                "date_time supports at most 7 fractional second digits."
            )
        # Python's fromisoformat supports up to 6 microsecond digits.
        normalized_frac = f".{frac_part[:6]}"
    else:
        normalized_frac = ""

    normalized_tz = "+00:00" if tz_part == "Z" else tz_part
    normalized_str = f"{base_part}{normalized_frac}{normalized_tz}"

    try:
        parsed = datetime.fromisoformat(normalized_str)
    except ValueError:
        raise serializers.ValidationError("date_time is not a valid calendar date/time.")

    if parsed.tzinfo is None:
        raise serializers.ValidationError("date_time must include a time zone.")

    utc_dt = parsed.astimezone(dt_timezone.utc)
    if utc_dt > timezone.now() + timedelta(days=1):
        raise serializers.ValidationError("date_time cannot be more than 1 day in the future.")

    return utc_dt


class StrictWholeNumberField(serializers.Field):
    """
    Accepts only plain Python int values within [min_value, max_value].
    Rejects booleans, floats, strings, and null.
    """

    def __init__(self, min_value, max_value, **kwargs):
        self.min_value = min_value
        self.max_value = max_value
        super().__init__(**kwargs)

    def to_internal_value(self, data):
        if isinstance(data, bool) or not isinstance(data, int):
            raise serializers.ValidationError("A whole number is required.")
        if data < self.min_value or data > self.max_value:
            raise serializers.ValidationError(
                f"Value must be between {self.min_value} and {self.max_value}."
            )
        return data


class StrictUnitFloatField(serializers.Field):
    """
    Accepts only int/float values in [0, 1].
    Rejects booleans, strings, null, NaN, and infinity.
    """

    def to_internal_value(self, data):
        if isinstance(data, bool) or not isinstance(data, (int, float)):
            raise serializers.ValidationError("A number between 0 and 1 is required.")
        value = float(data)
        if math.isnan(value) or math.isinf(value) or value < 0.0 or value > 1.0:
            raise serializers.ValidationError("peak_force must be between 0 and 1.")
        return value


class UploadSessionSerializer(serializers.Serializer):
    """
    Validates a rehabilitation session uploaded by the game.
    Extra fields such as patient_id or patient are ignored.
    """

    session_id = serializers.CharField(required=True)
    date_time = serializers.CharField(required=True)
    duration_seconds = StrictWholeNumberField(min_value=0, max_value=86400, required=True)
    score = StrictWholeNumberField(min_value=0, max_value=10000000, required=True)
    peak_force = StrictUnitFloatField(required=True)
    status = serializers.CharField(required=True)

    def to_internal_value(self, data):
        # Validate raw types before DRF CharField coerces numbers/booleans to strings.
        if "session_id" in data and not isinstance(data["session_id"], str):
            raise serializers.ValidationError({"session_id": ["session_id must be a GUID string."]})
        if "date_time" in data and not isinstance(data["date_time"], str):
            raise serializers.ValidationError({"date_time": ["date_time must be an ISO 8601 string."]})
        if "status" in data and not isinstance(data["status"], str):
            raise serializers.ValidationError({"status": ["status must be 'completed' or 'stopped_early'."]})
        return super().to_internal_value(data)

    def validate_session_id(self, value):
        if not UUID_HYPHEN_RE.match(value):
            raise serializers.ValidationError("session_id must be a valid hyphenated GUID.")
        # Normalize to lower-case 36-character hyphenated UUID.
        return str(uuid.UUID(value))

    def validate_date_time(self, value):
        return parse_iso_utc_datetime(value)

    def validate_status(self, value):
        if value not in ("completed", "stopped_early"):
            raise serializers.ValidationError("status must be 'completed' or 'stopped_early'.")
        return value
