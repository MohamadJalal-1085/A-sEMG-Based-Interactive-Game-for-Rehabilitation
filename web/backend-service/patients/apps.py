"""
Application configuration for the patients app.
"""

from django.apps import AppConfig


class PatientsConfig(AppConfig):
    # Default primary key field type for models in this app.
    default_auto_field = "django.db.models.BigAutoField"

    # Application package name.
    name = "patients"

    # Human-readable label in the admin and documentation.
    verbose_name = "Patient Management"
