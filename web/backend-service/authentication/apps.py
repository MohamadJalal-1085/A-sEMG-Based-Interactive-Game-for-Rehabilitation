from django.apps import AppConfig


class AuthenticationConfig(AppConfig):
    # BigAutoField is Django's default primary key type for any future models.
    default_auto_field = "django.db.models.BigAutoField"

    # Name must match the folder and INSTALLED_APPS entry.
    name = "authentication"

    # Human-readable name shown in Django admin and logs.
    verbose_name = "Authentication and Access Control"
