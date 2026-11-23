"""
Tests for the data_access models.

These tests verify:
1. Physiotherapist and Patient passwords are stored hashed, not plain text.
2. Assignment enforces one-physio-per-patient (unique patient PK).
3. Session can be saved with both valid status values.
"""

from django.test import TestCase
from django.db import IntegrityError
from django.utils import timezone
from django.contrib.admin.sites import AdminSite
from django.contrib.auth.hashers import make_password, identify_hasher

from .models import Physiotherapist, Patient, Assignment, Session
from .admin import PhysiotherapistAdmin, PatientAdmin


class PhysiotherapistPasswordTest(TestCase):
    """Verify that set_password stores a hash, and check_password works."""

    def test_password_is_hashed(self):
        physio = Physiotherapist.objects.create(
            username="dr_smith",
            password="temporary",  # will be overwritten
            full_name="Dr. Smith",
        )
        raw = "Secret123!"
        physio.set_password(raw)
        physio.save()

        physio.refresh_from_db()

        # The stored value must NOT be the raw password.
        self.assertNotEqual(physio.password, raw)
        # But check_password should still match.
        self.assertTrue(physio.check_password(raw))
        # And a wrong password should not match.
        self.assertFalse(physio.check_password("wrong"))


class PatientPasswordTest(TestCase):
    """Verify that set_password stores a hash, and check_password works."""

    def test_password_is_hashed(self):
        patient = Patient.objects.create(
            username="patient_001",
            password="temporary",
            name="Alice",
            age=30,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        raw = "PatientPass!"
        patient.set_password(raw)
        patient.save()

        patient.refresh_from_db()

        self.assertNotEqual(patient.password, raw)
        self.assertTrue(patient.check_password(raw))
        self.assertFalse(patient.check_password("wrong"))


class AssignmentUniquenessTest(TestCase):
    """Each patient can only be assigned to one physiotherapist."""

    def setUp(self):
        self.physio1 = Physiotherapist.objects.create(
            username="physio_a", password="x", full_name="A"
        )
        self.physio2 = Physiotherapist.objects.create(
            username="physio_b", password="x", full_name="B"
        )
        self.patient = Patient.objects.create(
            username="p1", password="x", name="Bob",
            age=25, target_muscle="quads", sessions_per_week=2,
        )

    def test_assignment_created(self):
        """A single assignment should work fine."""
        assignment = Assignment.objects.create(
            patient=self.patient, physiotherapist=self.physio1,
        )
        self.assertEqual(assignment.patient_id, self.patient.pk)

    def test_duplicate_assignment_fails(self):
        """Creating a second assignment for the same patient must fail."""
        Assignment.objects.create(
            patient=self.patient, physiotherapist=self.physio1,
        )
        with self.assertRaises(IntegrityError):
            # Attempting to assign the same patient to another physio
            # should violate the PK constraint.
            Assignment.objects.create(
                patient=self.patient, physiotherapist=self.physio2,
            )


class SessionStatusTest(TestCase):
    """Sessions can be saved with status 'completed' or 'stopped_early'."""

    def setUp(self):
        self.patient = Patient.objects.create(
            username="p2", password="x", name="Carol",
            age=40, target_muscle="deltoid", sessions_per_week=4,
        )

    def _create_session(self, session_id, status):
        """Helper: create a session with the given id and status."""
        return Session.objects.create(
            session_id=session_id,
            patient=self.patient,
            date_time=timezone.now(),
            duration_seconds=120,
            score=85,
            peak_force=12.5,
            status=status,
        )

    def test_completed_session(self):
        s = self._create_session(1001, "completed")
        s.refresh_from_db()
        self.assertEqual(s.status, "completed")

    def test_stopped_early_session(self):
        s = self._create_session(1002, "stopped_early")
        s.refresh_from_db()
        self.assertEqual(s.status, "stopped_early")



# ---------------------------------------------------------------------------
# Admin password-hashing tests
# ---------------------------------------------------------------------------

class PhysiotherapistAdminPasswordTest(TestCase):
    """Verify that PhysiotherapistAdmin hashes plain passwords and
    does NOT double-hash a value that is already a hash."""

    def setUp(self):
        # Build the admin class the same way Django does internally.
        self.admin = PhysiotherapistAdmin(Physiotherapist, AdminSite())

    def test_admin_hashes_plain_password(self):
        """When a plain-text password is saved through the admin,
        it should be stored as a hash, not as the raw string."""
        obj = Physiotherapist(
            username="admin_physio_1",
            password="PlainTextPass!",   # <-- not hashed yet
            full_name="Test Physio",
        )
        # save_model is what the admin calls when the user clicks Save.
        # request, form, change are not used by our override for hashing,
        # so we can pass None/False safely.
        self.admin.save_model(request=None, obj=obj, form=None, change=False)

        obj.refresh_from_db()
        # The stored value must be a valid hash, not the raw password.
        self.assertNotEqual(obj.password, "PlainTextPass!")
        self.assertTrue(obj.check_password("PlainTextPass!"))

    def test_admin_does_not_double_hash(self):
        """If the password field already holds a hash (e.g. editing a
        different field), save_model must NOT hash it again."""
        # Pre-hash the password ourselves.
        already_hashed = make_password("OriginalPass!")
        obj = Physiotherapist(
            username="admin_physio_2",
            password=already_hashed,
            full_name="Test Physio 2",
        )
        self.admin.save_model(request=None, obj=obj, form=None, change=True)

        obj.refresh_from_db()
        # The stored hash should be identical to what we put in —
        # it must NOT have been hashed a second time.
        self.assertEqual(obj.password, already_hashed)
        # And the original raw password must still verify correctly.
        self.assertTrue(obj.check_password("OriginalPass!"))


class PatientAdminPasswordTest(TestCase):
    """Verify that PatientAdmin hashes plain passwords and
    does NOT double-hash a value that is already a hash."""

    def setUp(self):
        self.admin = PatientAdmin(Patient, AdminSite())

    def test_admin_hashes_plain_password(self):
        """Plain-text password saved through the admin is hashed."""
        obj = Patient(
            username="admin_patient_1",
            password="PatientPlain!",
            name="Test Patient",
            age=28,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        self.admin.save_model(request=None, obj=obj, form=None, change=False)

        obj.refresh_from_db()
        self.assertNotEqual(obj.password, "PatientPlain!")
        self.assertTrue(obj.check_password("PatientPlain!"))

    def test_admin_does_not_double_hash(self):
        """Already-hashed password is left untouched by the admin."""
        already_hashed = make_password("PatientOriginal!")
        obj = Patient(
            username="admin_patient_2",
            password=already_hashed,
            name="Test Patient 2",
            age=35,
            target_muscle="quads",
            sessions_per_week=2,
        )
        self.admin.save_model(request=None, obj=obj, form=None, change=True)

        obj.refresh_from_db()
        self.assertEqual(obj.password, already_hashed)
        self.assertTrue(obj.check_password("PatientOriginal!"))
