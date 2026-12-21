"""
Application configuration for the sessionapi app.
"""

from django.apps import AppConfig


class SessionapiConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "sessionapi"
    verbose_name = "Session API"
