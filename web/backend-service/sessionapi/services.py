"""
Session Management service functions for SessionAPI.
"""

from datetime import timezone as dt_timezone
from django.db import IntegrityError, transaction
from data_access.models import Session


def serialize_session(session):
    """Format a Session instance for API responses (no internal id or patient_id)."""
    return {
        "session_id": session.session_id,
        "date_time": session.date_time.astimezone(dt_timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
        "duration_seconds": session.duration_seconds,
        "score": session.score,
        "peak_force": session.peak_force,
        "status": session.status,
        "uploaded_at": session.uploaded_at.astimezone(dt_timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
    }


def upload_session(patient, validated_data):
    """
    Save a new session for `patient`, or detect an existing session_id.

    Returns:
    - ("created", session) when a new row is created
    - ("duplicate_own", existing_session) when this patient already uploaded the session_id
    - ("conflict", None) when another patient already owns this session_id
    """
    session_id = validated_data["session_id"]

    with transaction.atomic():
        existing = Session.objects.filter(session_id=session_id).first()
        if existing is not None:
            if existing.patient_id == patient.pk:
                return "duplicate_own", existing
            return "conflict", None

        try:
            # Savepoint around the insert only so an IntegrityError from a race
            # does not break the outer transaction when reading the winning row.
            with transaction.atomic():
                session = Session.objects.create(
                    patient=patient,
                    session_id=session_id,
                    date_time=validated_data["date_time"],
                    duration_seconds=validated_data["duration_seconds"],
                    score=validated_data["score"],
                    peak_force=validated_data["peak_force"],
                    status=validated_data["status"],
                )
            return "created", session
        except IntegrityError:
            winner = Session.objects.filter(session_id=session_id).first()
            if winner is not None:
                if winner.patient_id == patient.pk:
                    return "duplicate_own", winner
                return "conflict", None
            raise


def list_patient_sessions(patient_id, start_dt=None, end_dt=None, limit=100):
    """
    Return a patient's sessions ordered newest-first (date_time, then uploaded_at),
    filtered in a single database query.
    """
    qs = Session.objects.filter(patient_id=patient_id)
    if start_dt is not None:
        qs = qs.filter(date_time__gte=start_dt)
    if end_dt is not None:
        qs = qs.filter(date_time__lt=end_dt)

    sessions = qs.order_by("-date_time", "-uploaded_at")[:limit]
    return [serialize_session(session) for session in sessions]
