"""
Django admin registrations for the Data Access models.

The admin is how the dev team creates physiotherapist accounts
(see PROJECT_CONTEXT.md section 6).  When saving a Physiotherapist
or Patient through the admin, we hash the password if it was entered
as plain text, so the team can type a password in the admin form
without worrying about hashing.
"""

from django.contrib import admin
from django.contrib.auth.hashers import identify_hasher

from .models import Physiotherapist, Patient, Assignment, Session


def _is_already_hashed(value):
    """
    Return True if *value* looks like a Django password hash.

    Django hashes start with an algorithm prefix like "pbkdf2_sha256$".
    identify_hasher() will raise ValueError if the string is not a hash.
    """
    try:
        identify_hasher(value)
        return True
    except ValueError:
        return False


class PhysiotherapistAdmin(admin.ModelAdmin):
    # Hide the raw hash in the list; show username and full_name instead.
    list_display = ("physio_id", "username", "full_name")

    def save_model(self, request, obj, form, change):
        # Hash the password only if the user typed a new plain-text password.
        if not _is_already_hashed(obj.password):
            obj.set_password(obj.password)
        super().save_model(request, obj, form, change)


class PatientAdmin(admin.ModelAdmin):
    list_display = ("patient_id", "username", "name", "target_muscle")

    def save_model(self, request, obj, form, change):
        if not _is_already_hashed(obj.password):
            obj.set_password(obj.password)
        super().save_model(request, obj, form, change)


class SessionAdmin(admin.ModelAdmin):
    """Read-only admin for Session: sessions are fixed once uploaded (SDD 3.5)."""

    list_display = ("id", "session_id", "patient", "date_time", "status", "uploaded_at")
    readonly_fields = (
        "id",
        "session_id",
        "patient",
        "date_time",
        "duration_seconds",
        "score",
        "peak_force",
        "status",
        "uploaded_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# Register all four models so they appear in the Django admin panel.
admin.site.register(Physiotherapist, PhysiotherapistAdmin)
admin.site.register(Patient, PatientAdmin)
admin.site.register(Assignment)
admin.site.register(Session, SessionAdmin)
