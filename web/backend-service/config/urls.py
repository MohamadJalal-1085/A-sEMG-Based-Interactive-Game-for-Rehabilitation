"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include, re_path
from sessionapi.views import PatientSessionHistoryView
from config.dashboard import serve_dashboard

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('authentication.urls')),
    path('api/patients/<str:patient_id>/sessions/', PatientSessionHistoryView.as_view(), name='patient-session-history'),
    path('api/patients/', include('patients.urls')),
    path('api/sessions/', include('sessionapi.urls')),
    # Built dashboard + SPA fallback. Must stay LAST. It never matches api/ or
    # admin/ (with or without a trailing slash), so unknown API URLs still return
    # Django's 404 and APPEND_SLASH redirects (/admin -> /admin/) still work.
    re_path(r'^(?!(?:api|admin)(?:/|$))(?P<path>.*)$', serve_dashboard, name='dashboard'),
]
