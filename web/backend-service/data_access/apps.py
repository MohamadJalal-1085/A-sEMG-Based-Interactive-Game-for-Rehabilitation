from django.apps import AppConfig


class DataAccessConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    # This name must match the string in INSTALLED_APPS.
    name = "data_access"
