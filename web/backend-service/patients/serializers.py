"""
Serializers for the patients app.

Defines input validation for patient registration (UC-01).
Uses a plain Serializer (NOT ModelSerializer) so any unlisted fields
sent by the client (such as username, password, or physiotherapist id)
are automatically excluded and ignored.
"""

from rest_framework import serializers


class StrictIntegerField(serializers.IntegerField):
    """
    An IntegerField that strictly rejects boolean values and floating-point numbers.

    In Python, bool is a subclass of int (isinstance(True, int) is True),
    so standard integer fields might coerce True to 1 or False to 0.
    """

    default_error_messages = {
        "invalid": "A valid integer is required.",
    }

    def to_internal_value(self, data):
        # Reject booleans explicitly (True/False)
        if isinstance(data, bool):
            self.fail("invalid")
        # Reject floating-point numbers (e.g. 22.5)
        if isinstance(data, float):
            self.fail("invalid")
        # Reject string representations with decimals (e.g. "22.5")
        if isinstance(data, str) and "." in data:
            self.fail("invalid")
        return super().to_internal_value(data)


class RegisterPatientSerializer(serializers.Serializer):
    """
    Validates patient registration input from the physiotherapist.

    Fields:
    - name: required, max 255 characters, non-blank.
    - age: required, integer between 1 and 120.
    - target_muscle: required, max 100 characters, non-blank.
    - sessions_per_week: required, integer between 1 and 14.
    - notes: optional string, defaults to empty string.
    - confirm_new: optional boolean, default False. When True, skips the
      duplicate check so a genuinely different person with the same name
      and age can be registered. Never saved to the database.
    """

    name = serializers.CharField(
        max_length=255,
        required=True,
        allow_blank=False,
        trim_whitespace=True,
    )
    age = StrictIntegerField(
        required=True,
        min_value=1,
        max_value=120,
    )
    target_muscle = serializers.CharField(
        max_length=100,
        required=True,
        allow_blank=False,
        trim_whitespace=True,
    )
    sessions_per_week = StrictIntegerField(
        required=True,
        min_value=1,
        max_value=14,
    )
    notes = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        default="",
        trim_whitespace=True,
    )
    # confirm_new overrides the duplicate guard; not a patient field.
    confirm_new = serializers.BooleanField(
        required=False,
        default=False,
    )

    def validate_name(self, value):
        trimmed = value.strip()
        if not trimmed:
            raise serializers.ValidationError("Name cannot be blank.")
        return trimmed

    def validate_target_muscle(self, value):
        trimmed = value.strip()
        if not trimmed:
            raise serializers.ValidationError("Target muscle cannot be blank.")
        return trimmed

    def validate_notes(self, value):
        if value is None:
            return ""
        return value.strip()
