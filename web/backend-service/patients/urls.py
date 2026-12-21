"""
URL routing for the patients app.

Prefix: /api/patients/
"""

from django.urls import path
from .views import PatientDetailView, PatientListCreateView

app_name = "patients"

urlpatterns = [
    # GET (list) and POST (registration) /api/patients/
    path("", PatientListCreateView.as_view(), name="patient-list"),
    # GET /api/patients/<id>/ (use str so non-numeric IDs reach the view and get JSON 404)
    path("<str:patient_id>/", PatientDetailView.as_view(), name="patient-detail"),
]
