"""
Data Access layer — database models.

These four models mirror the database schema in PROJECT_CONTEXT.md section 5.
Only this app talks directly to the database; every other component goes
through these models (or managers/querysets we add later).
"""

from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
from django.contrib.auth.hashers import make_password, check_password


# ---------------------------------------------------------------------------
# Physiotherapist
# ---------------------------------------------------------------------------
class Physiotherapist(models.Model):
    """
    A physiotherapist account.

    Accounts are created by the dev team through the Django admin, never
    through the app's public API (see PROJECT_CONTEXT.md section 6).
    """

    physio_id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=150, unique=True)

    # Stores a PBKDF2 hash, never the raw password.
    password = models.CharField(max_length=255)

    full_name = models.CharField(max_length=255)

    # --- Brute-force protection fields (used later by the auth layer) ---
    failed_attempts = models.IntegerField(default=0)
    # null = not locked; a future datetime = locked until that moment.
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "physiotherapist"

    def __str__(self):
        return self.username

    # -- Password helpers (no login logic here, just hashing) --

    def set_password(self, raw):
        """Hash *raw* and store the result in self.password."""
        self.password = make_password(raw)

    def check_password(self, raw):
        """Return True if *raw* matches the stored hash."""
        return check_password(raw, self.password)


# ---------------------------------------------------------------------------
# Patient
# ---------------------------------------------------------------------------
class Patient(models.Model):
    """
    A patient registered by a physiotherapist.

    The system generates the username and a random password, shown once
    (see PROJECT_CONTEXT.md section 6).
    """

    patient_id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=150, unique=True)

    # Stores a PBKDF2 hash, never the raw password.
    password = models.CharField(max_length=255)

    name = models.CharField(max_length=255)
    age = models.IntegerField()
    target_muscle = models.CharField(max_length=100)
    sessions_per_week = models.IntegerField()

    # Optional extra info a physio can write when registering the patient.
    notes = models.TextField(blank=True, default="")

    # --- Brute-force protection fields ---
    failed_attempts = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "patient"

    def __str__(self):
        return self.username

    def set_password(self, raw):
        """Hash *raw* and store the result in self.password."""
        self.password = make_password(raw)

    def check_password(self, raw):
        """Return True if *raw* matches the stored hash."""
        return check_password(raw, self.password)


# ---------------------------------------------------------------------------
# Assignment
# ---------------------------------------------------------------------------
class Assignment(models.Model):
    """
    Links one patient to exactly one physiotherapist.

    The patient field is the primary key (OneToOneField), so each patient
    can appear only once — enforcing the "one physio per patient" rule.
    """

    patient = models.OneToOneField(
        Patient,
        primary_key=True,
        db_column="patient_id",   # Matches the SDD column name.
        on_delete=models.CASCADE,  # If the patient is deleted, remove the assignment.
    )
    physiotherapist = models.ForeignKey(
        Physiotherapist,
        db_column="physio_id",    # Matches the SDD column name.
        on_delete=models.PROTECT,  # Cannot delete a physio who still has patients.
    )
    # Automatically set to the moment the row is created.
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "assignment"

    def __str__(self):
        return f"{self.patient} → {self.physiotherapist}"


# ---------------------------------------------------------------------------
# Session
# ---------------------------------------------------------------------------
class Session(models.Model):
    """
    A single rehabilitation game session uploaded by the game application.

    The game creates a GUID session_id when a session starts and sends it
    with the upload. Keeping session_id unique ensures a repeated upload
    after a network failure will not create a duplicate row.
    """

    # GUID string created by the game (36 chars, e.g. 550e8400-e29b-41d4-a716-446655440000).
    session_id = models.CharField(max_length=36, unique=True)

    patient = models.ForeignKey(
        Patient,
        db_column="patient_id",
        on_delete=models.PROTECT,  # Cannot delete a patient who has sessions.
    )

    date_time = models.DateTimeField()  # When the session happened (stored in UTC).
    duration_seconds = models.IntegerField(validators=[MinValueValidator(0)])
    score = models.IntegerField(validators=[MinValueValidator(0)])
    peak_force = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )  # Normalized EMG peak force in range 0..1.

    # Only two valid values; we store the full word so the database is readable.
    STATUS_CHOICES = [
        ("completed", "Completed"),
        ("stopped_early", "Stopped Early"),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)

    # Automatically set when the row is first saved (upload time).
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "session"
        # Speed up "show sessions for this patient ordered by date" queries.
        indexes = [
            models.Index(
                fields=["patient", "date_time"],
                name="idx_session_patient_date",
            ),
        ]

    def __str__(self):
        return f"Session {self.session_id} ({self.status})"
