"""
Views for the Patient Management API.

Stage 6 adds patient details (GET /api/patients/<id>/).
Stage 4 implements the real patient list (GET /api/patients/).
Stage 3 added duplicate detection (409) and row-level locking.
Stage 2 added patient registration (POST /api/patients/).
"""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from authentication.audit import audit_event
from authentication.permissions import IsPhysiotherapist
from .serializers import RegisterPatientSerializer
from .services import get_patient_details, list_patients, parse_patient_id, register_patient


class PatientListCreateView(APIView):
    """
    API endpoint for managing patients.

    - GET: Return the list of patients assigned to the authenticated physiotherapist.
    - POST: Register a new patient assigned to the authenticated physiotherapist.
      Returns 409 if a duplicate is detected and confirm_new is False.
    """

    permission_classes = [IsPhysiotherapist]

    def get(self, request):
        # Delegate ownership filtering and query execution to the services layer
        patients = list_patients(request.user.instance)
        audit_event("patient_list", "ok", "physiotherapist", request.user.id)
        response = Response({"patients": patients}, status=status.HTTP_200_OK)
        response["Cache-Control"] = "no-store"
        return response

    def post(self, request):
        serializer = RegisterPatientSerializer(data=request.data)
        if not serializer.is_valid():
            # Format errors: one short message per invalid field (RAD UC-01 ALT 3a)
            formatted_errors = {
                field: str(messages[0]) if isinstance(messages, (list, tuple)) else str(messages)
                for field, messages in serializer.errors.items()
            }
            return Response({"errors": formatted_errors}, status=status.HTTP_400_BAD_REQUEST)

        # Delegate to the services layer (duplicate check + creation).
        outcome, obj, raw_password = register_patient(
            physiotherapist=request.user.instance,
            validated_data=serializer.validated_data,
        )

        if outcome == "duplicate":
            # RAD UC-01 ALT 4a: warn the physiotherapist and return the existing record.
            existing = obj
            audit_event(
                "patient_register",
                "duplicate",
                "physiotherapist",
                request.user.id,
                "patient",
                existing.pk,
            )
            data = {
                "error": "patient_exists",
                "message": "This patient already exists.",
                "existing_patient": {
                    "id": existing.pk,
                    "username": existing.username,
                    "name": existing.name,
                    "age": existing.age,
                    "target_muscle": existing.target_muscle,
                },
            }
            response = Response(data, status=status.HTTP_409_CONFLICT)
            response["Cache-Control"] = "no-store"
            return response

        # outcome == "created"
        patient = obj
        audit_event(
            "patient_register",
            "ok",
            "physiotherapist",
            request.user.id,
            "patient",
            patient.pk,
        )
        data = {
            "patient": {
                "id": patient.pk,
                "username": patient.username,
                "name": patient.name,
                "age": patient.age,
                "target_muscle": patient.target_muscle,
                "sessions_per_week": patient.sessions_per_week,
                "notes": patient.notes,
            },
            "credentials": {
                "username": patient.username,
                "password": raw_password,
            },
        }

        response = Response(data, status=status.HTTP_201_CREATED)
        response["Cache-Control"] = "no-store"
        return response


class PatientDetailView(APIView):
    """
    API endpoint for retrieving one patient's details (GET /api/patients/<id>/).

    Enforces physiotherapist role first, then ownership filtering (SDD 3.5).
    Returns 404 for missing, foreign, non-numeric, or out-of-range IDs.
    """

    permission_classes = [IsPhysiotherapist]

    def get(self, request, patient_id):
        patient = get_patient_details(request.user.instance, patient_id)
        if patient is None:
            parsed_id = parse_patient_id(patient_id)
            target_id = parsed_id if parsed_id is not None else "invalid"
            audit_event(
                "patient_details",
                "not_found",
                "physiotherapist",
                request.user.id,
                "patient",
                target_id,
            )
            response = Response(
                {"error": "not_found", "message": "Patient not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        else:
            audit_event(
                "patient_details",
                "ok",
                "physiotherapist",
                request.user.id,
                "patient",
                patient["id"],
            )
            response = Response({"patient": patient}, status=status.HTTP_200_OK)

        response["Cache-Control"] = "no-store"
        return response
