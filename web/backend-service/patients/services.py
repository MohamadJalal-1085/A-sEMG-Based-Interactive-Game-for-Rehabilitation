"""
Patient Management component (services layer).

Implements business logic for patient management (SDD 3.2, SDD section 4, RAD UC-01, UC-07):
- Username generation from name and age
- Cryptographically secure password generation
- Atomic registration with duplicate detection and row-level locking
- Username collision retry (SDD 3.6, issue 7)
- Listing patients assigned to a physiotherapist
"""

import re
import secrets
import unicodedata
from django.db import IntegrityError, transaction
from django.db.models import Count, Max, Q
from django.db.models.functions import Lower
from django.utils import timezone

from data_access.models import Assignment, Patient, Physiotherapist
from progress.calculations import (
    PROJECT_TIME_ZONE,
    days_left_in_week,
    is_low_activity,
    progress_status,
    week_bounds,
)


# Character sets for secure password generation.
# Excludes look-alike characters: 0, O, o, 1, l, I.
UPPERCASE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
LOWERCASE_CHARS = "abcdefghijkmnpqrstuvwxyz"
DIGIT_CHARS = "23456789"
ALL_PASSWORD_CHARS = UPPERCASE_CHARS + LOWERCASE_CHARS + DIGIT_CHARS

# Maximum retries when a username is taken at insert time (SDD 3.6, issue 7).
MAX_USERNAME_RETRIES = 5

# Maximum signed 32-bit integer supported by PostgreSQL integer columns.
MAX_PG_INT = 2147483647


def normalize_name(name: str) -> str:
    """
    Normalize a patient name for duplicate comparison.

    - Strip leading/trailing whitespace.
    - Collapse internal runs of whitespace to a single space.
    - Apply casefold (case-insensitive, Unicode-aware).
    - Accents are NOT removed: "Élodie" and "Elodie" are different patients.
    """
    collapsed = " ".join(name.split())   # strip + collapse internal spaces
    return collapsed.casefold()          # case-insensitive Unicode comparison


def find_duplicate(physiotherapist, name: str, age: int):
    """
    Look for an existing patient of THIS physiotherapist with the same age and
    normalized name.

    Only the logged-in physiotherapist's own patients are compared.
    Patients of other physiotherapists are never examined, so their existence
    is never revealed (follows the spirit of SDD 3.5).

    Returns the duplicate Patient instance (oldest by id), or None.
    """
    target_normalized = normalize_name(name)

    # Fetch only patients assigned to this physiotherapist with the same age.
    # Using Assignment to traverse the relationship.
    candidates = Patient.objects.filter(
        assignment__physiotherapist=physiotherapist,
        age=age,
    ).order_by("patient_id")   # oldest first

    for candidate in candidates:
        if normalize_name(candidate.name) == target_normalized:
            return candidate

    return None


def generate_username(name: str, age: int) -> str:
    """
    Generate a patient username based on the first name and age.

    Algorithm:
    1. Take the first word of the name.
    2. Lowercase and remove accents (unicodedata NFKD).
    3. Retain only ASCII letters a-z.
    4. If no usable letters remain, fallback to 'patient'.
    5. Append age digits.
    6. If the username already exists in the Patient table, append _2, _3, ...

    The final uniqueness guarantee is the database unique constraint (SDD 3.6, issue 7).
    """
    words = name.strip().split()
    first_word = words[0] if words else ""

    # Normalize diacritics and strip non-ASCII letters
    normalized = unicodedata.normalize("NFKD", first_word.lower())
    clean_base = re.sub(r"[^a-z]", "", normalized)

    # Fallback to 'patient' if the name contained no usable ASCII letters
    base = clean_base if clean_base else "patient"
    candidate = f"{base}{age}"

    # Disambiguate if already taken in the database
    counter = 2
    while Patient.objects.filter(username=candidate).exists():
        candidate = f"{base}{age}_{counter}"
        counter += 1

    return candidate


def _next_username(username: str, name: str, age: int) -> str:
    """
    Given a username that caused an IntegrityError, return the next free one.

    Called only inside register_patient's retry loop.
    """
    return generate_username(name, age)


def generate_password() -> str:
    """
    Generate a 12-character cryptographically secure random password.

    Rules:
    - 12 characters total.
    - Excludes look-alike characters: 0, O, o, 1, l, I.
    - Guarantees at least one uppercase letter, one lowercase letter, and one digit.
    - Uses the Python secrets module for cryptographic randomness.
    """
    # Guarantee at least one character from each required class
    chars = [
        secrets.choice(UPPERCASE_CHARS),
        secrets.choice(LOWERCASE_CHARS),
        secrets.choice(DIGIT_CHARS),
    ]

    # Fill remaining 9 characters from all allowed characters
    for _ in range(9):
        chars.append(secrets.choice(ALL_PASSWORD_CHARS))

    # Cryptographically shuffle the characters using SystemRandom
    rng = secrets.SystemRandom()
    rng.shuffle(chars)

    return "".join(chars)


def register_patient(physiotherapist, validated_data):
    """
    Register a new patient for the given physiotherapist.

    Parameters:
    - physiotherapist: Physiotherapist model instance (the logged-in user).
    - validated_data: dict from RegisterPatientSerializer (already clean).
      Must include confirm_new (bool) to control the duplicate check.

    Returns one of:
    - ("created", patient, raw_password) when registration succeeds.
    - ("duplicate", existing_patient, None) when a duplicate exists and
      confirm_new is False.

    Flow (SDD 3.6, issue 7):
    1. Enter a single transaction.atomic() so the lock, check, and insert
       are all or nothing.
    2. Lock this physiotherapist's row with select_for_update() so that two
       parallel registrations by the same physiotherapist queue behind each
       other, making the duplicate check and the insert safe.
    3. Run duplicate check unless confirm_new is True.
    4. Create Patient (with username collision retry) and Assignment.
    """
    name = validated_data["name"]
    age = validated_data["age"]
    target_muscle = validated_data["target_muscle"]
    sessions_per_week = validated_data["sessions_per_week"]
    notes = validated_data.get("notes", "")
    confirm_new = validated_data.get("confirm_new", False)

    raw_password = generate_password()

    with transaction.atomic():
        # Lock this physiotherapist's row so parallel registrations by the same
        # physiotherapist run one after another (SDD 3.6, issue 7).
        Physiotherapist.objects.select_for_update().get(pk=physiotherapist.pk)

        # Duplicate check: only skip when the physiotherapist explicitly confirms.
        if not confirm_new:
            duplicate = find_duplicate(physiotherapist, name, age)
            if duplicate is not None:
                return "duplicate", duplicate, None

        # Generate the initial username candidate.
        username = generate_username(name, age)

        # Try to save the Patient. If two requests picked the same username at
        # the same instant, the database unique constraint raises IntegrityError.
        # Retry with the next free username, up to MAX_USERNAME_RETRIES times
        # (SDD 3.6, issue 7).
        for attempt in range(MAX_USERNAME_RETRIES):
            try:
                # Use a savepoint so only the failed Patient.save() is rolled
                # back, not the whole transaction (the lock must stay).
                with transaction.atomic():
                    patient = Patient(
                        username=username,
                        name=name,
                        age=age,
                        target_muscle=target_muscle,
                        sessions_per_week=sessions_per_week,
                        notes=notes,
                        failed_attempts=0,
                        locked_until=None,
                    )
                    patient.set_password(raw_password)
                    patient.save()
                break  # Save succeeded; exit the retry loop.
            except IntegrityError:
                if attempt == MAX_USERNAME_RETRIES - 1:
                    raise  # All retries exhausted; propagate.
                username = generate_username(name, age)  # Pick a new candidate.

        # Create the Assignment linking the new patient to this physiotherapist.
        # If this fails, the outer transaction.atomic() rolls back the Patient too.
        Assignment.objects.create(
            patient=patient,
            physiotherapist=physiotherapist,
        )

    return "created", patient, raw_password


def _annotated_assignments_queryset(physiotherapist, now):
    """
    Build the ownership-filtered Assignment queryset with progress annotations
    (last_session and done_this_week) in a single SQL query.

    Shared by list_patients and get_patient_details so both always agree.
    """
    week_start, next_week_start = week_bounds(now)
    return (
        Assignment.objects.filter(physiotherapist=physiotherapist)
        .select_related("patient")
        .annotate(
            # Newest session across all statuses (completed and stopped_early)
            last_session=Max("patient__session__date_time"),
            # Completed sessions only within the local Monday-to-Sunday week
            done_this_week=Count(
                "patient__session",
                filter=Q(
                    patient__session__status="completed",
                    patient__session__date_time__gte=week_start,
                    patient__session__date_time__lt=next_week_start,
                ),
            ),
        )
    )


def _serialize_assignment(assignment, days_left, now, include_notes=False):
    """
    Convert an annotated Assignment row into a patient response dictionary.

    Shared by list_patients and get_patient_details so progress fields and
    date formatting can never disagree.
    """
    patient = assignment.patient
    last_session_dt = assignment.last_session
    done_count = assignment.done_this_week or 0

    data = {
        "id": patient.pk,
        "username": patient.username,
        "name": patient.name,
        "age": patient.age,
        "target_muscle": patient.target_muscle,
        "sessions_per_week": patient.sessions_per_week,
        "assigned_at": assignment.assigned_at.isoformat(),
        "last_session": (
            last_session_dt.astimezone(PROJECT_TIME_ZONE).isoformat()
            if last_session_dt is not None
            else None
        ),
        "sessions_this_week": done_count,
        "status": progress_status(patient.sessions_per_week, done_count, days_left),
        "low_activity": is_low_activity(last_session_dt, assignment.assigned_at, now),
    }
    if include_notes:
        data["notes"] = patient.notes
    return data


def parse_patient_id(raw_id):
    """
    Parse a URL patient_id into a positive 32-bit PostgreSQL integer (1..2147483647).

    Accepts only plain ASCII digits (no sign, spaces, decimals, or leading '+').
    Returns the integer value, or None if invalid or out of range.
    """
    if isinstance(raw_id, int) and not isinstance(raw_id, bool):
        return raw_id if 1 <= raw_id <= MAX_PG_INT else None
    if not isinstance(raw_id, str) or not raw_id.isascii() or not raw_id.isdigit():
        return None
    value = int(raw_id)
    if value < 1 or value > MAX_PG_INT:
        return None
    return value


def list_patients(physiotherapist, now=None):
    """
    Return the patients assigned to the given physiotherapist (SDD section 4, UC-07).

    - Ownership filter: queries only Assignment rows belonging to this physiotherapist (SDD 3.5).
    - Single query: _annotated_assignments_queryset fetches patient details,
      last_session, and completed sessions this week in one SQL query.
    - Ordering: case-insensitive name order, then patient_id for ties.
    - Progress fields are calculated on read and never stored (SDD 3.4).
    - Returns only safe list fields (never password, hash, notes, failed_attempts, or locked_until).
    """
    if now is None:
        now = timezone.now()

    days_left = days_left_in_week(now)
    assignments = _annotated_assignments_queryset(physiotherapist, now).order_by(
        Lower("patient__name"), "patient__patient_id"
    )

    return [
        _serialize_assignment(assignment, days_left, now, include_notes=False)
        for assignment in assignments
    ]


def get_patient_details(physiotherapist, patient_id, now=None):
    """
    Return the detail dictionary for one patient assigned to `physiotherapist`,
    or None if the id is invalid, the patient does not exist, or the patient
    belongs to another physiotherapist (SDD 3.5, section 4).
    """
    parsed_id = parse_patient_id(patient_id)
    if parsed_id is None:
        return None

    if now is None:
        now = timezone.now()

    days_left = days_left_in_week(now)

    try:
        assignment = _annotated_assignments_queryset(physiotherapist, now).get(
            patient__patient_id=parsed_id
        )
    except Assignment.DoesNotExist:
        return None

    return _serialize_assignment(assignment, days_left, now, include_notes=True)
