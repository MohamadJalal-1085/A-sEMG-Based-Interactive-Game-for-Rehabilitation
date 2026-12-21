"""
URL routing for the AuthAPI.

Matches SDD section 4 interfaces:
- POST /api/auth/login/
- POST /api/auth/refresh/
- POST /api/auth/logout/
- POST /api/auth/check/
"""

from django.urls import path
from .views import LoginView, RefreshTokenView, LogoutView, CheckTokenView

app_name = "authentication"

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("refresh/", RefreshTokenView.as_view(), name="refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("check/", CheckTokenView.as_view(), name="check"),
]
