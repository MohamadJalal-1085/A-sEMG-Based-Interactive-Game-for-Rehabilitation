"""
URL routing for SessionAPI (/api/sessions/).
"""

from django.urls import path
from .views import SessionUploadView

app_name = "sessionapi"

urlpatterns = [
    path("", SessionUploadView.as_view(), name="session-upload"),
]
