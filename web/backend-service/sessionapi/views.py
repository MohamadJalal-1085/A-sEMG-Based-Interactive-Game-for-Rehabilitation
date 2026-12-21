"""
Views for SessionAPI:
- POST /api/sessions/ (patient upload)
- GET  /api/sessions/ (patient history for the game)
- GET  /api/patients/<id>/sessions/ (physiotherapist history for the dashboard)
"""

import uuid

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from authentication.audit import audit_event
from authentication.permissions import IsPatient, IsPhysiotherapist
from patients.services import get_patient_details, parse_patient_id
from .serializers import UUID_HYPHEN_RE, UploadSessionSerializer, parse_history_query_params
from .services import list_patient_sessions, serialize_session, upload_session


def _extract_valid_session_id(data):
    """Return lower-case 36-char UUID if valid, otherwise 'unknown'."""
    try:
        if not isinstance(data, dict):
            return "unknown"
        raw = data.get("session_id")
        if isinstance(raw, str) and UUID_HYPHEN_RE.match(raw):
            return str(uuid.UUID(raw))
    except Exception:
        pass
    return "unknown"


class SessionUploadView(APIView):
    """
    GET /api/sessions/  - return the authenticated patient's own sessions.
    POST /api/sessions/ - upload a completed or stopped-early game session.
    Accessible only with a patient access token (IsPatient).
    """

    permission_classes = [IsPatient]

    def permission_denied(self, request, message=None, code=None):
        # Log 403 role rejections on POST (never 401 unauthenticated requests).
        if (
            request.successful_authenticator
            and getattr(request.user, "is_authenticated", False)
            and request.method == "POST"
        ):
            audit_event(
                "session_upload",
                "forbidden",
                user_role=getattr(request.user, "role", None),
                user_id=getattr(request.user, "id", None),
                target_type="session",
                target_id=_extract_valid_session_id(request.data),
            )
        super().permission_denied(request, message=message, code=code)

    def get(self, request):
        cleaned, errors = parse_history_query_params(
            request.query_params, allow_date_range=False
        )
        if errors:
            return Response({"errors": errors}, status=status.HTTP_400_BAD_REQUEST)

        sessions = list_patient_sessions(
            patient_id=request.user.instance.pk,
            limit=cleaned["limit"],
        )
        audit_event("session_history_own", "ok", "patient", request.user.id)
        return Response({"sessions": sessions}, status=status.HTTP_200_OK)

    def post(self, request):
        if not isinstance(request.data, dict):
            audit_event(
                "session_upload",
                "invalid",
                "patient",
                request.user.id,
                "session",
                "unknown",
            )
            return Response(
                {"errors": {"non_field_errors": "Request body must be a JSON object."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = UploadSessionSerializer(data=request.data)
        if not serializer.is_valid():
            audit_event(
                "session_upload",
                "invalid",
                "patient",
                request.user.id,
                "session",
                _extract_valid_session_id(request.data),
            )
            formatted_errors = {
                field: str(messages[0]) if isinstance(messages, (list, tuple)) else str(messages)
                for field, messages in serializer.errors.items()
            }
            return Response({"errors": formatted_errors}, status=status.HTTP_400_BAD_REQUEST)

        session_id = serializer.validated_data["session_id"]
        outcome, session = upload_session(
            patient=request.user.instance,
            validated_data=serializer.validated_data,
        )

        if outcome == "conflict":
            audit_event(
                "session_upload",
                "conflict",
                "patient",
                request.user.id,
                "session",
                session_id,
            )
            return Response(
                {
                    "error": "session_id_conflict",
                    "message": "This session_id is already in use.",
                },
                status=status.HTTP_409_CONFLICT,
            )

        if outcome == "duplicate_own":
            audit_event(
                "session_upload",
                "repeat",
                "patient",
                request.user.id,
                "session",
                session_id,
            )
            return Response(serialize_session(session), status=status.HTTP_200_OK)

        audit_event(
            "session_upload",
            "created",
            "patient",
            request.user.id,
            "session",
            session_id,
        )
        return Response(serialize_session(session), status=status.HTTP_201_CREATED)


class PatientSessionHistoryView(APIView):
    """
    GET /api/patients/<id>/sessions/ - return one patient's session history
    for the authenticated physiotherapist.
    """

    permission_classes = [IsPhysiotherapist]

    def get(self, request, patient_id):
        # Reuse patients app's ID validation and ownership check.
        patient = get_patient_details(request.user.instance, patient_id)
        if patient is None:
            parsed_id = parse_patient_id(patient_id)
            target_id = parsed_id if parsed_id is not None else "unknown"
            audit_event(
                "patient_sessions_view",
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
            response["Cache-Control"] = "no-store"
            return response

        cleaned, errors = parse_history_query_params(
            request.query_params, allow_date_range=True
        )
        if errors:
            audit_event(
                "patient_sessions_view",
                "invalid",
                "physiotherapist",
                request.user.id,
                "patient",
                patient["id"],
            )
            return Response({"errors": errors}, status=status.HTTP_400_BAD_REQUEST)

        sessions = list_patient_sessions(
            patient_id=patient["id"],
            start_dt=cleaned["start_dt"],
            end_dt=cleaned["end_dt"],
            limit=cleaned["limit"],
        )
        audit_event(
            "patient_sessions_view",
            "ok",
            "physiotherapist",
            request.user.id,
            "patient",
            patient["id"],
        )
        response = Response({"sessions": sessions}, status=status.HTTP_200_OK)
        response["Cache-Control"] = "no-store"
        return response
