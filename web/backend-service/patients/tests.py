"""
Tests for the patients app.

Stage 1: Access control rules on GET /api/patients/ (6 tests).
Stage 2: Patient registration on POST /api/patients/ (UC-01).
"""

from datetime import datetime, timedelta
from unittest import mock
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from data_access.models import Assignment, Patient, Physiotherapist, Session
from patients.services import get_patient_details, list_patients
from progress.calculations import PROJECT_TIME_ZONE


class PatientAccessRulesTests(TestCase):
    """Verifies authentication and role-based permissions on /api/patients/."""

    def setUp(self):
        self.client = APIClient()
        self.endpoint = reverse("patients:patient-list")

        # Create a test physiotherapist
        self.physio = Physiotherapist.objects.create(
            username="dr_test_physio",
            full_name="Dr. Test Physio",
        )
        self.physio.set_password("PhysioPassword123!")
        self.physio.save()

        # Create a test patient
        self.patient = Patient.objects.create(
            username="test_patient",
            name="Test Patient",
            age=40,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        self.patient.set_password("PatientPassword123!")
        self.patient.save()

    # -------------------------------------------------------------------------
    # Stage 1 GET tests (Access rules)
    # -------------------------------------------------------------------------

    def test_no_token_returns_401(self):
        """Rule 1: No Authorization header returns 401 Unauthorized."""
        response = self.client.get(self.endpoint)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_garbage_token_returns_401(self):
        """Rule 2a: Malformed or invalid token returns 401 Unauthorized."""
        response = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION="Bearer malformed.garbage.token",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_expired_token_returns_401(self):
        """Rule 2b: Expired access token returns 401 Unauthorized."""
        token = AccessToken()
        token["user_id"] = self.physio.pk
        token["role"] = "physiotherapist"
        token.set_exp(lifetime=-timedelta(minutes=1))

        response = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {str(token)}",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patient_token_returns_403(self):
        """Rule 3: Patient access token returns 403 Forbidden."""
        refresh = RefreshToken()
        refresh["user_id"] = self.patient.pk
        refresh["role"] = "patient"
        access_token = str(refresh.access_token)

        response = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {access_token}",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_physiotherapist_token_returns_200(self):
        """Rule 4: Physiotherapist access token returns 200 OK with empty patient list."""
        refresh = RefreshToken()
        refresh["user_id"] = self.physio.pk
        refresh["role"] = "physiotherapist"
        access_token = str(refresh.access_token)

        response = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {access_token}",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"patients": []})

    def test_token_with_non_existent_user_id_returns_401(self):
        """Token with role physiotherapist but deleted/non-existent user_id returns 401."""
        refresh = RefreshToken()
        refresh["user_id"] = 999999
        refresh["role"] = "physiotherapist"
        access_token = str(refresh.access_token)

        response = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {access_token}",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # -------------------------------------------------------------------------
    # Stage 2 POST tests (Patient registration UC-01)
    # -------------------------------------------------------------------------

    def _get_physio_token(self, physio_instance=None):
        target = physio_instance or self.physio
        refresh = RefreshToken()
        refresh["user_id"] = target.pk
        refresh["role"] = "physiotherapist"
        return str(refresh.access_token)

    def test_post_no_token_returns_401(self):
        """POST without token returns 401 Unauthorized."""
        payload = {
            "name": "Jane Doe",
            "age": 25,
            "target_muscle": "quadriceps",
            "sessions_per_week": 3,
        }
        response = self.client.post(self.endpoint, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_post_patient_token_returns_403(self):
        """POST with patient token returns 403 Forbidden."""
        refresh = RefreshToken()
        refresh["user_id"] = self.patient.pk
        refresh["role"] = "patient"
        token = str(refresh.access_token)

        payload = {
            "name": "Jane Doe",
            "age": 25,
            "target_muscle": "quadriceps",
            "sessions_per_week": 3,
        }
        response = self.client.post(
            self.endpoint,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_register_patient_success(self):
        """Successful registration returns 201, creates Patient and Assignment."""
        token = self._get_physio_token()
        payload = {
            "name": "Alice Wonderland",
            "age": 28,
            "target_muscle": "quadriceps",
            "sessions_per_week": 4,
            "notes": "Post-surgery recovery.",
        }

        response = self.client.post(
            self.endpoint,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Verify Patient record created
        patient = Patient.objects.get(name="Alice Wonderland")
        self.assertEqual(patient.age, 28)
        self.assertEqual(patient.target_muscle, "quadriceps")
        self.assertEqual(patient.sessions_per_week, 4)
        self.assertEqual(patient.notes, "Post-surgery recovery.")
        self.assertEqual(patient.failed_attempts, 0)
        self.assertIsNone(patient.locked_until)

        # Verify Assignment record created linking to this physiotherapist
        assignment = Assignment.objects.get(patient=patient)
        self.assertEqual(assignment.physiotherapist, self.physio)

        # Verify response structure
        self.assertIn("patient", response.data)
        self.assertIn("credentials", response.data)
        self.assertEqual(response.data["patient"]["id"], patient.pk)
        self.assertEqual(response.data["patient"]["username"], patient.username)
        self.assertEqual(response.data["patient"]["name"], "Alice Wonderland")
        self.assertEqual(response.data["patient"]["age"], 28)
        self.assertEqual(response.data["patient"]["target_muscle"], "quadriceps")
        self.assertEqual(response.data["patient"]["sessions_per_week"], 4)
        self.assertEqual(response.data["patient"]["notes"], "Post-surgery recovery.")

        # Verify credentials structure and password length
        credentials = response.data["credentials"]
        self.assertEqual(credentials["username"], patient.username)
        raw_password = credentials["password"]
        self.assertEqual(len(raw_password), 12)

    def test_password_is_hashed_and_not_returned_in_patient_object(self):
        """Stored password is a hash; raw password is confirmed by check_password; hash is never returned."""
        token = self._get_physio_token()
        payload = {
            "name": "David Miller",
            "age": 35,
            "target_muscle": "hamstrings",
            "sessions_per_week": 3,
        }

        response = self.client.post(
            self.endpoint,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        patient = Patient.objects.get(name="David Miller")
        raw_password = response.data["credentials"]["password"]

        # Ensure database holds a hash, not the plain text
        self.assertNotEqual(patient.password, raw_password)
        self.assertTrue(patient.password.startswith("pbkdf2_"))
        self.assertTrue(patient.check_password(raw_password))

        # Ensure password hash never appears in patient dictionary or anywhere in the response
        self.assertNotIn("password", response.data["patient"])
        self.assertNotIn(patient.password, str(response.data))

    def test_returned_credentials_allow_login(self):
        """Credentials returned upon registration can be used immediately to log in."""
        token = self._get_physio_token()
        payload = {
            "name": "Sarah Connor",
            "age": 29,
            "target_muscle": "triceps",
            "sessions_per_week": 2,
        }

        reg_res = self.client.post(
            self.endpoint,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(reg_res.status_code, status.HTTP_201_CREATED)

        username = reg_res.data["credentials"]["username"]
        password = reg_res.data["credentials"]["password"]

        login_res = self.client.post(
            reverse("authentication:login"),
            {"username": username, "password": password, "role": "patient"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_res.data)
        self.assertEqual(login_res.data["role"], "patient")

    def test_cache_control_no_store_header_present(self):
        """Response 201 must include Cache-Control: no-store."""
        token = self._get_physio_token()
        payload = {
            "name": "Peter Parker",
            "age": 21,
            "target_muscle": "wrist_extensors",
            "sessions_per_week": 3,
        }
        response = self.client.post(
            self.endpoint,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.headers.get("Cache-Control"), "no-store")

    def test_second_physiotherapist_assignment(self):
        """Patient registration is assigned to the authenticated physiotherapist."""
        physio2 = Physiotherapist.objects.create(
            username="dr_second_physio",
            full_name="Dr. Second Physio",
        )
        physio2.set_password("SecurePass123!")
        physio2.save()

        token2 = self._get_physio_token(physio_instance=physio2)
        payload = {
            "name": "Bruce Wayne",
            "age": 34,
            "target_muscle": "deltoids",
            "sessions_per_week": 5,
        }
        response = self.client.post(
            self.endpoint,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token2}",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        patient = Patient.objects.get(name="Bruce Wayne")
        assignment = Assignment.objects.get(patient=patient)
        self.assertEqual(assignment.physiotherapist, physio2)
        self.assertNotEqual(assignment.physiotherapist, self.physio)

    def test_missing_required_fields_returns_400(self):
        """Missing any required field returns 400 with field named in errors and nothing saved."""
        token = self._get_physio_token()
        initial_patient_count = Patient.objects.count()

        required_fields = ["name", "age", "target_muscle", "sessions_per_week"]
        base_payload = {
            "name": "Clark Kent",
            "age": 33,
            "target_muscle": "pectoralis",
            "sessions_per_week": 3,
        }

        for field in required_fields:
            payload = base_payload.copy()
            del payload[field]
            response = self.client.post(
                self.endpoint,
                payload,
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("errors", response.data)
            self.assertIn(field, response.data["errors"])
            self.assertIsInstance(response.data["errors"][field], str)

        self.assertEqual(Patient.objects.count(), initial_patient_count)

    def test_invalid_field_values_return_400(self):
        """Invalid field values return 400 with field named in errors and nothing saved."""
        token = self._get_physio_token()
        initial_patient_count = Patient.objects.count()

        invalid_cases = [
            ("age", 0),
            ("age", 121),
            ("age", "abc"),
            ("age", 22.5),
            ("age", True),
            ("sessions_per_week", 0),
            ("sessions_per_week", 15),
            ("name", "   "),
            ("name", "A" * 256),
        ]

        base_payload = {
            "name": "Diana Prince",
            "age": 27,
            "target_muscle": "gastrocnemius",
            "sessions_per_week": 3,
        }

        for field, invalid_value in invalid_cases:
            payload = base_payload.copy()
            payload[field] = invalid_value
            response = self.client.post(
                self.endpoint,
                payload,
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
            self.assertEqual(
                response.status_code,
                status.HTTP_400_BAD_REQUEST,
                f"Expected 400 for {field}={invalid_value}, got {response.status_code}",
            )
            self.assertIn("errors", response.data)
            self.assertIn(field, response.data["errors"])

        self.assertEqual(Patient.objects.count(), initial_patient_count)

    def test_notes_omitted_saved_as_empty_string(self):
        """When notes is omitted from the request, it is saved as an empty string."""
        token = self._get_physio_token()
        payload = {
            "name": "Barry Allen",
            "age": 26,
            "target_muscle": "tibialis_anterior",
            "sessions_per_week": 4,
        }
        response = self.client.post(
            self.endpoint,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        patient = Patient.objects.get(name="Barry Allen")
        self.assertEqual(patient.notes, "")
        self.assertEqual(response.data["patient"]["notes"], "")

    def test_client_extra_fields_ignored(self):
        """Extra fields sent by client (username, password, physiotherapist, id) are ignored."""
        token = self._get_physio_token()
        payload = {
            "name": "Victor Stone",
            "age": 24,
            "target_muscle": "biceps",
            "sessions_per_week": 3,
            "username": "injected_username",
            "password": "injected_password",
            "physiotherapist": 99999,
            "id": 88888,
        }
        response = self.client.post(
            self.endpoint,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        patient = Patient.objects.get(name="Victor Stone")
        # Username must follow the generator rule, not the injected value
        self.assertEqual(patient.username, "victor24")
        self.assertNotEqual(patient.username, "injected_username")

        # Assignment must link to authenticated physiotherapist
        assignment = Assignment.objects.get(patient=patient)
        self.assertEqual(assignment.physiotherapist, self.physio)

    def test_username_generation_examples_and_disambiguation(self):
        """Verifies username generation rules, accent removal, fallback, and duplicate suffixes."""
        token = self._get_physio_token()

        # 1. "Qusai Ahmad", 22 -> "qusai22"
        res1 = self.client.post(
            self.endpoint,
            {"name": "Qusai Ahmad", "age": 22, "target_muscle": "biceps", "sessions_per_week": 3},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res1.data["patient"]["username"], "qusai22")

        # 2. "Élodie Çelik", 30 -> lowercase ASCII ending in 30 ("elodie30")
        res2 = self.client.post(
            self.endpoint,
            {"name": "Élodie Çelik", "age": 30, "target_muscle": "quadriceps", "sessions_per_week": 2},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res2.data["patient"]["username"], "elodie30")

        # 3. "123 456", 40 -> "patient40" (no usable ASCII letters fallback)
        res3 = self.client.post(
            self.endpoint,
            {"name": "123 456", "age": 40, "target_muscle": "forearm", "sessions_per_week": 1},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(res3.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res3.data["patient"]["username"], "patient40")

        # 4. Taken username gets "_2" (confirm_new=True skips the duplicate check)
        res4 = self.client.post(
            self.endpoint,
            {"name": "Qusai Ahmad", "age": 22, "target_muscle": "biceps", "sessions_per_week": 3, "confirm_new": True},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(res4.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res4.data["patient"]["username"], "qusai22_2")

        # 5. Taken username again gets "_3" (confirm_new=True skips the duplicate check)
        res5 = self.client.post(
            self.endpoint,
            {"name": "Qusai Ahmad", "age": 22, "target_muscle": "biceps", "sessions_per_week": 3, "confirm_new": True},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(res5.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res5.data["patient"]["username"], "qusai22_3")

    def test_two_registrations_produce_different_passwords(self):
        """Two consecutive registrations must generate distinct passwords."""
        token = self._get_physio_token()
        payload1 = {"name": "User One", "age": 20, "target_muscle": "biceps", "sessions_per_week": 2}
        payload2 = {"name": "User Two", "age": 21, "target_muscle": "biceps", "sessions_per_week": 2}

        res1 = self.client.post(self.endpoint, payload1, format="json", HTTP_AUTHORIZATION=f"Bearer {token}")
        res2 = self.client.post(self.endpoint, payload2, format="json", HTTP_AUTHORIZATION=f"Bearer {token}")

        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)

        pass1 = res1.data["credentials"]["password"]
        pass2 = res2.data["credentials"]["password"]
        self.assertNotEqual(pass1, pass2)

    def test_assignment_failure_rolls_back_patient_creation(self):
        """If creating the Assignment fails, the transaction rolls back and no Patient row is saved."""
        token = self._get_physio_token()
        payload = {
            "name": "Failed Assignment Test",
            "age": 45,
            "target_muscle": "quadriceps",
            "sessions_per_week": 3,
        }

        with mock.patch("patients.services.Assignment.objects.create", side_effect=RuntimeError("Database failure")):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    self.endpoint,
                    payload,
                    format="json",
                    HTTP_AUTHORIZATION=f"Bearer {token}",
                )

        # Confirm rollback: no Patient row remains in the database
        self.assertFalse(Patient.objects.filter(name="Failed Assignment Test").exists())


# =============================================================================
# Stage 3: Duplicate warning and safe creation
# =============================================================================

class PatientDuplicateTests(TestCase):
    """
    Tests for the duplicate detection (409) and confirm_new override.
    RAD UC-01 ALT 4a; SDD section 4 PatientAPI; SDD 3.6 issue 7.
    """

    def setUp(self):
        self.client = APIClient()
        self.endpoint = reverse("patients:patient-list")

        # Primary physiotherapist
        self.physio = Physiotherapist.objects.create(
            username="dr_dup_physio",
            full_name="Dr. Duplicate Physio",
        )
        self.physio.set_password("PhysioPass123!")
        self.physio.save()

        # Second physiotherapist (different owner)
        self.physio2 = Physiotherapist.objects.create(
            username="dr_other_physio",
            full_name="Dr. Other Physio",
        )
        self.physio2.set_password("OtherPass123!")
        self.physio2.save()

    def _token(self, physio):
        """Return a valid access token string for the given physiotherapist."""
        refresh = RefreshToken()
        refresh["user_id"] = physio.pk
        refresh["role"] = "physiotherapist"
        return str(refresh.access_token)

    def _register(self, payload, physio=None):
        """POST to /api/patients/ as the given physio (default: self.physio)."""
        token = self._token(physio or self.physio)
        return self.client.post(
            self.endpoint,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

    # -------------------------------------------------------------------------
    # Duplicate detection
    # -------------------------------------------------------------------------

    def test_same_name_and_age_same_physio_second_is_409(self):
        """
        Registering the same name and age twice under the same physiotherapist
        returns 409 on the second request; only one Patient row and one
        Assignment are created.
        """
        payload = {
            "name": "Qusai Ahmad",
            "age": 22,
            "target_muscle": "biceps",
            "sessions_per_week": 3,
        }
        res1 = self._register(payload)
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)

        res2 = self._register(payload)
        self.assertEqual(res2.status_code, status.HTTP_409_CONFLICT)

        # Exactly one Patient row and one Assignment must exist.
        self.assertEqual(Patient.objects.filter(name="Qusai Ahmad", age=22).count(), 1)
        self.assertEqual(
            Assignment.objects.filter(physiotherapist=self.physio).count(), 1
        )

    def test_409_body_contains_correct_fields(self):
        """
        The 409 body must contain error "patient_exists" and the existing
        patient's id, username, name, age, and target_muscle.
        No password or hash field must appear anywhere in the response.
        """
        payload = {
            "name": "Fatima Al-Zahra",
            "age": 30,
            "target_muscle": "quadriceps",
            "sessions_per_week": 4,
        }
        self._register(payload)
        res = self._register(payload)
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)

        body = res.json()
        self.assertEqual(body["error"], "patient_exists")
        self.assertIn("existing_patient", body)
        ep = body["existing_patient"]
        self.assertIn("id", ep)
        self.assertIn("username", ep)
        self.assertEqual(ep["name"], "Fatima Al-Zahra")
        self.assertEqual(ep["age"], 30)
        self.assertEqual(ep["target_muscle"], "quadriceps")

        # Must NOT expose any password or hash
        self.assertNotIn("password", ep)
        self.assertNotIn("credentials", body)
        body_text = str(body)
        patient = Patient.objects.get(name="Fatima Al-Zahra", age=30)
        self.assertNotIn(patient.password, body_text)

    def test_name_case_and_spaces_still_409(self):
        """
        ' qusai   AHMAD ' with the same age is treated as a duplicate of
        'Qusai Ahmad' (casefold + whitespace collapse).
        """
        self._register({
            "name": "Qusai Ahmad",
            "age": 22,
            "target_muscle": "biceps",
            "sessions_per_week": 3,
        })
        res = self._register({
            "name": " qusai   AHMAD ",
            "age": 22,
            "target_muscle": "deltoids",
            "sessions_per_week": 2,
        })
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)

    def test_different_age_is_not_duplicate(self):
        """Same name but different age is NOT a duplicate; must return 201."""
        self._register({
            "name": "Qusai Ahmad",
            "age": 22,
            "target_muscle": "biceps",
            "sessions_per_week": 3,
        })
        res = self._register({
            "name": "Qusai Ahmad",
            "age": 23,
            "target_muscle": "biceps",
            "sessions_per_week": 3,
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_same_name_and_age_different_physio_is_201(self):
        """
        The same name and age registered by a DIFFERENT physiotherapist must
        succeed (201) with no warning, and must not reveal the other
        physiotherapist's patient.
        """
        # physio registers a patient first
        self._register({
            "name": "Shared Name",
            "age": 35,
            "target_muscle": "hamstrings",
            "sessions_per_week": 2,
        })

        # physio2 registers the same name/age — must be allowed
        res = self._register(
            {
                "name": "Shared Name",
                "age": 35,
                "target_muscle": "hamstrings",
                "sessions_per_week": 2,
            },
            physio=self.physio2,
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        # Two Patient rows must exist (one per physio)
        self.assertEqual(Patient.objects.filter(name="Shared Name", age=35).count(), 2)

    # -------------------------------------------------------------------------
    # confirm_new override
    # -------------------------------------------------------------------------

    def test_confirm_new_true_creates_second_patient(self):
        """
        confirm_new=True on a duplicate must return 201 and create a second
        Patient row assigned to the logged-in physiotherapist.
        The new username gets a '_2' suffix because the first is already taken.
        """
        payload = {
            "name": "Qusai Ahmad",
            "age": 22,
            "target_muscle": "biceps",
            "sessions_per_week": 3,
        }
        res1 = self._register(payload)
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        username1 = res1.data["patient"]["username"]

        res2 = self._register({**payload, "confirm_new": True})
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
        username2 = res2.data["patient"]["username"]

        # Second patient gets a disambiguated username
        self.assertNotEqual(username1, username2)
        self.assertTrue(username2.endswith("_2"))

        # Both are assigned to the same physiotherapist
        self.assertEqual(Patient.objects.filter(name="Qusai Ahmad", age=22).count(), 2)
        self.assertEqual(
            Assignment.objects.filter(physiotherapist=self.physio).count(), 2
        )

    def test_confirm_new_not_saved_or_returned(self):
        """
        confirm_new must not appear in the response patient object and must
        not be saved to the database.
        """
        payload = {
            "name": "Invisible Field",
            "age": 28,
            "target_muscle": "deltoids",
            "sessions_per_week": 2,
            "confirm_new": True,
        }
        res = self._register(payload)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        patient_data = res.data["patient"]
        self.assertNotIn("confirm_new", patient_data)
        # Verify the Patient model has no confirm_new attribute
        patient = Patient.objects.get(pk=patient_data["id"])
        self.assertFalse(hasattr(patient, "confirm_new"))

    def test_confirm_new_true_invalid_data_returns_400(self):
        """confirm_new=True does not skip field validation; invalid data still returns 400."""
        res = self._register({
            "name": "Valid Name",
            "age": 999,          # out of range
            "target_muscle": "biceps",
            "sessions_per_week": 3,
            "confirm_new": True,
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("age", res.data["errors"])

    # -------------------------------------------------------------------------
    # Username collision retry (SDD 3.6, issue 7)
    # -------------------------------------------------------------------------

    def test_username_collision_retry_succeeds(self):
        """
        When generate_username returns a name that is already taken at insert
        time (simulated by pre-creating a patient with that username), the
        service retries and returns a free username without a 500 error.
        """
        # Pre-create a patient occupying the expected username "retry40"
        taken = Patient(
            username="retry40",
            name="Retry User",
            age=40,
            target_muscle="biceps",
            sessions_per_week=2,
        )
        taken.set_password("SomePassword1!")
        taken.save()
        Assignment.objects.create(patient=taken, physiotherapist=self.physio)

        # Now register a patient whose username would normally be "retry40"
        res = self._register({
            "name": "Retry User",
            "age": 40,
            "target_muscle": "deltoids",
            "sessions_per_week": 3,
            "confirm_new": True,   # skip duplicate check; focus on username retry
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        # The new patient must have a different username
        new_username = res.data["patient"]["username"]
        self.assertNotEqual(new_username, "retry40")

    # -------------------------------------------------------------------------
    # Row lock (select_for_update)
    # -------------------------------------------------------------------------

    def test_select_for_update_is_called_during_registration(self):
        """
        The physiotherapist row must be locked with select_for_update() so
        that parallel registrations queue behind each other.
        """
        with mock.patch(
            "patients.services.Physiotherapist.objects.select_for_update",
            wraps=Physiotherapist.objects.select_for_update,
        ) as mock_sfu:
            self._register({
                "name": "Lock Test Patient",
                "age": 25,
                "target_muscle": "biceps",
                "sessions_per_week": 2,
            })
            mock_sfu.assert_called_once()


# =============================================================================
# Stage 4: Real patient list (GET /api/patients/)
# =============================================================================

class PatientListTests(TestCase):
    """
    Tests for listing a physiotherapist's assigned patients (UC-07 step 2).
    SDD section 4 PatientAPI; SDD 3.5 Authorization Enforcement.
    """

    def setUp(self):
        self.client = APIClient()
        self.endpoint = reverse("patients:patient-list")

        self.physio = Physiotherapist.objects.create(
            username="dr_list_physio",
            full_name="Dr. List Physio",
        )
        self.physio.set_password("PhysioPass123!")
        self.physio.save()

        self.physio2 = Physiotherapist.objects.create(
            username="dr_list_other",
            full_name="Dr. List Other",
        )
        self.physio2.set_password("OtherPass123!")
        self.physio2.save()

    def _token(self, physio):
        """Return a valid access token string for the given physiotherapist."""
        refresh = RefreshToken()
        refresh["user_id"] = physio.pk
        refresh["role"] = "physiotherapist"
        return str(refresh.access_token)

    def _create_patient(self, physio, username, name, age=30, target_muscle="biceps", sessions_per_week=3, notes="Private notes"):
        """Helper to insert a Patient and assign them to the given physiotherapist."""
        patient = Patient(
            username=username,
            name=name,
            age=age,
            target_muscle=target_muscle,
            sessions_per_week=sessions_per_week,
            notes=notes,
        )
        patient.set_password("HiddenPass123!")
        patient.save()
        Assignment.objects.create(patient=patient, physiotherapist=physio)
        return patient

    def test_list_returns_three_assigned_patients_with_exact_fields(self):
        """A physiotherapist with 3 patients receives exactly those 3 with the expected fields."""
        self._create_patient(self.physio, "anna20", "Anna One", age=20, target_muscle="biceps", sessions_per_week=2)
        self._create_patient(self.physio, "brian25", "Brian Two", age=25, target_muscle="triceps", sessions_per_week=3)
        self._create_patient(self.physio, "claire30", "Claire Three", age=30, target_muscle="deltoids", sessions_per_week=4)

        response = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        patients = response.json()["patients"]
        self.assertEqual(len(patients), 3)

        expected_keys = {
            "id",
            "username",
            "name",
            "age",
            "target_muscle",
            "sessions_per_week",
            "assigned_at",
            "last_session",
            "sessions_this_week",
            "status",
            "low_activity",
        }
        for item in patients:
            self.assertEqual(set(item.keys()), expected_keys)
            # assigned_at must be a non-empty ISO 8601 timestamp string
            self.assertIsInstance(item["assigned_at"], str)
            self.assertIn("T", item["assigned_at"])

    def test_list_excludes_sensitive_and_detail_only_fields(self):
        """List items must never contain password, hash, notes, failed_attempts, or locked_until."""
        p = self._create_patient(self.physio, "secret30", "Secret Patient", notes="Confidential medical note")

        response = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        item = response.json()["patients"][0]
        forbidden_fields = ("password", "hash", "notes", "failed_attempts", "locked_until")
        for field in forbidden_fields:
            self.assertNotIn(field, item)

        # Ensure neither the password hash nor the private note appears anywhere in the JSON
        body_text = str(response.json())
        self.assertNotIn(p.password, body_text)
        self.assertNotIn("Confidential medical note", body_text)

    def test_list_isolates_patients_by_physiotherapist(self):
        """Another physiotherapist's patients must never appear or be countable."""
        p1 = self._create_patient(self.physio, "p1_user", "Owner One Patient")
        p2 = self._create_patient(self.physio2, "p2_user", "Owner Two Patient")

        res1 = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        list1 = res1.json()["patients"]
        self.assertEqual(len(list1), 1)
        self.assertEqual(list1[0]["id"], p1.pk)

        res2 = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio2)}",
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        list2 = res2.json()["patients"]
        self.assertEqual(len(list2), 1)
        self.assertEqual(list2[0]["id"], p2.pk)

    def test_list_empty_for_physiotherapist_with_no_patients(self):
        """A physiotherapist with no assigned patients gets {"patients": []}."""
        # Create a patient for physio2 only, leaving self.physio empty
        self._create_patient(self.physio2, "other_only", "Other Only")

        response = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"patients": []})

    def test_list_ordering_case_insensitive_name_then_id(self):
        """Patients are ordered by name (case-insensitive) and then id on ties."""
        bob = self._create_patient(self.physio, "bob20", "bob")
        alice_upper = self._create_patient(self.physio, "alice20", "Alice")
        alice_lower = self._create_patient(self.physio, "alice21", "alice")

        response = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        returned_ids = [item["id"] for item in response.json()["patients"]]
        # "Alice" (lower id) -> "alice" (higher id) -> "bob"
        self.assertEqual(returned_ids, [alice_upper.pk, alice_lower.pk, bob.pk])

    def test_registered_patient_via_post_appears_in_next_get(self):
        """A patient created through POST /api/patients/ immediately appears in GET."""
        token = self._token(self.physio)
        post_res = self.client.post(
            self.endpoint,
            {
                "name": "Newly Registered",
                "age": 29,
                "target_muscle": "quadriceps",
                "sessions_per_week": 4,
            },
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(post_res.status_code, status.HTTP_201_CREATED)
        created_id = post_res.json()["patient"]["id"]

        get_res = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        patients = get_res.json()["patients"]
        self.assertEqual(len(patients), 1)
        self.assertEqual(patients[0]["id"], created_id)
        self.assertEqual(patients[0]["name"], "Newly Registered")

    def test_list_query_count_does_not_grow_with_patient_count(self):
        """GET /api/patients/ runs a constant number of queries (no N+1 query per patient)."""
        token = self._token(self.physio)

        # 1 patient: 1 auth lookup + 1 joined list query = 2 queries
        self._create_patient(self.physio, "q1", "Patient 1")
        with self.assertNumQueries(2):
            res1 = self.client.get(
                self.endpoint,
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res1.json()["patients"]), 1)

        # Add 4 more patients (5 total): still exactly 2 queries
        for i in range(2, 6):
            self._create_patient(self.physio, f"q{i}", f"Patient {i}")

        with self.assertNumQueries(2):
            res5 = self.client.get(
                self.endpoint,
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
        self.assertEqual(res5.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res5.json()["patients"]), 5)

    def test_list_response_includes_cache_control_no_store(self):
        """GET /api/patients/ returns Cache-Control: no-store header."""
        response = self.client.get(
            self.endpoint,
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.headers.get("Cache-Control"), "no-store")


# =============================================================================
# Stage 5: Progress fields in patient list
# =============================================================================

class PatientProgressTests(TestCase):
    """
    Tests for last_session, sessions_this_week, status, and low_activity
    in list_patients() and GET /api/patients/ (RAD UC-07 step 2 and ALT 4b).
    """

    def setUp(self):
        self.client = APIClient()
        self.endpoint = reverse("patients:patient-list")
        self._session_counter = 1000

        self.physio = Physiotherapist.objects.create(
            username="dr_prog_physio",
            full_name="Dr. Progress Physio",
        )
        self.physio.set_password("PhysioPass123!")
        self.physio.save()

        self.physio2 = Physiotherapist.objects.create(
            username="dr_prog_other",
            full_name="Dr. Other Progress",
        )
        self.physio2.set_password("OtherPass123!")
        self.physio2.save()

    def _token(self, physio):
        refresh = RefreshToken()
        refresh["user_id"] = physio.pk
        refresh["role"] = "physiotherapist"
        return str(refresh.access_token)

    def _create_patient(self, physio, username, name, sessions_per_week=3, assigned_at=None):
        patient = Patient(
            username=username,
            name=name,
            age=30,
            target_muscle="biceps",
            sessions_per_week=sessions_per_week,
        )
        patient.set_password("HiddenPass123!")
        patient.save()
        assignment = Assignment.objects.create(patient=patient, physiotherapist=physio)
        if assigned_at is not None:
            # Override auto_now_add for deterministic date testing
            Assignment.objects.filter(pk=assignment.pk).update(assigned_at=assigned_at)
        return patient

    def _create_session(self, patient, date_time, session_status="completed"):
        self._session_counter += 1
        return Session.objects.create(
            session_id=f"00000000-0000-0000-0000-{self._session_counter:012d}",
            patient=patient,
            date_time=date_time,
            duration_seconds=300,
            score=100,
            peak_force=0.75,
            status=session_status,
        )

    def test_patient_with_no_sessions_defaults(self):
        """No sessions -> last_session None, sessions_this_week 0, low_activity False if recent."""
        now = datetime(2026, 12, 2, 12, 0, tzinfo=PROJECT_TIME_ZONE)  # Wednesday
        self._create_patient(
            self.physio,
            "nosess1",
            "No Sessions",
            sessions_per_week=3,
            assigned_at=datetime(2026, 12, 1, 10, 0, tzinfo=PROJECT_TIME_ZONE),
        )

        items = list_patients(self.physio, now=now)
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertIsNone(item["last_session"])
        self.assertEqual(item["sessions_this_week"], 0)
        self.assertEqual(item["status"], "on_track")
        self.assertFalse(item["low_activity"])

    def test_completed_sessions_week_boundary_counting(self):
        """Counts completed sessions >= Monday 00:00, excludes previous week."""
        now = datetime(2026, 12, 2, 12, 0, tzinfo=PROJECT_TIME_ZONE)  # Wednesday
        p = self._create_patient(self.physio, "week1", "Week Test", sessions_per_week=3)

        # Previous week (Sunday 23:59) -> excluded
        self._create_session(p, datetime(2026, 11, 29, 23, 59, tzinfo=PROJECT_TIME_ZONE))
        # Exactly Monday 00:00 -> included
        self._create_session(p, datetime(2026, 11, 30, 0, 0, tzinfo=PROJECT_TIME_ZONE))
        # Wednesday morning -> included
        self._create_session(p, datetime(2026, 12, 2, 9, 0, tzinfo=PROJECT_TIME_ZONE))

        items = list_patients(self.physio, now=now)
        self.assertEqual(items[0]["sessions_this_week"], 2)

    def test_stopped_early_excluded_from_week_count_but_used_for_last_session(self):
        """stopped_early does not count toward sessions_this_week, but updates last_session."""
        now = datetime(2026, 12, 2, 12, 0, tzinfo=PROJECT_TIME_ZONE)
        p = self._create_patient(self.physio, "early1", "Early Stop", sessions_per_week=3)

        self._create_session(p, datetime(2026, 11, 30, 10, 0, tzinfo=PROJECT_TIME_ZONE), "completed")
        newest = datetime(2026, 12, 2, 11, 0, tzinfo=PROJECT_TIME_ZONE)
        self._create_session(p, newest, "stopped_early")

        items = list_patients(self.physio, now=now)
        self.assertEqual(items[0]["sessions_this_week"], 1)
        self.assertEqual(items[0]["last_session"], newest.isoformat())

    def test_last_session_is_newest_of_any_status(self):
        """last_session reflects the newest session regardless of status, in Europe/Istanbul."""
        now = datetime(2026, 12, 3, 12, 0, tzinfo=PROJECT_TIME_ZONE)
        p = self._create_patient(self.physio, "newest1", "Newest Test")

        self._create_session(p, datetime(2026, 12, 1, 10, 0, tzinfo=PROJECT_TIME_ZONE), "stopped_early")
        newest_completed = datetime(2026, 12, 3, 8, 30, tzinfo=PROJECT_TIME_ZONE)
        self._create_session(p, newest_completed, "completed")

        items = list_patients(self.physio, now=now)
        self.assertEqual(items[0]["last_session"], newest_completed.isoformat())

    def test_statuses_complete_on_track_behind_for_fixed_dates(self):
        """Verifies complete, on_track, and behind statuses on Saturday (days_left=1)."""
        saturday = datetime(2026, 12, 5, 14, 0, tzinfo=PROJECT_TIME_ZONE)  # Saturday, days_left=1

        p_complete = self._create_patient(self.physio, "comp1", "A Complete", sessions_per_week=3)
        for day in (1, 2, 3):
            self._create_session(p_complete, datetime(2026, 12, day, 10, 0, tzinfo=PROJECT_TIME_ZONE))

        p_track = self._create_patient(self.physio, "track1", "B OnTrack", sessions_per_week=3)
        self._create_session(p_track, datetime(2026, 12, 2, 10, 0, tzinfo=PROJECT_TIME_ZONE))

        p_behind = self._create_patient(self.physio, "behind1", "C Behind", sessions_per_week=3)
        # 0 sessions this week on Saturday -> remaining 3 > days_left + 1 (2) -> behind

        items = list_patients(self.physio, now=saturday)
        by_name = {item["name"]: item for item in items}
        self.assertEqual(by_name["A Complete"]["status"], "complete")
        self.assertEqual(by_name["B OnTrack"]["status"], "on_track")
        self.assertEqual(by_name["C Behind"]["status"], "behind")

    def test_low_activity_three_days_vs_two_days_old(self):
        """low_activity is True when newest session is 3 days old, False when 2 days old."""
        now = datetime(2026, 12, 5, 15, 0, tzinfo=PROJECT_TIME_ZONE)
        old_assigned = datetime(2026, 11, 20, 10, 0, tzinfo=PROJECT_TIME_ZONE)

        p_recent = self._create_patient(self.physio, "rec1", "A Recent", assigned_at=old_assigned)
        # 2 days ago (Dec 3) -> inside window (Dec 3 00:00) -> False
        self._create_session(p_recent, datetime(2026, 12, 3, 9, 0, tzinfo=PROJECT_TIME_ZONE))

        p_stale = self._create_patient(self.physio, "stale1", "B Stale", assigned_at=old_assigned)
        # 3 days ago (Dec 2) -> before window (Dec 3 00:00) -> True
        self._create_session(p_stale, datetime(2026, 12, 2, 20, 0, tzinfo=PROJECT_TIME_ZONE))

        items = list_patients(self.physio, now=now)
        by_name = {item["name"]: item for item in items}
        self.assertFalse(by_name["A Recent"]["low_activity"])
        self.assertTrue(by_name["B Stale"]["low_activity"])

    def test_other_physio_sessions_never_affect_result(self):
        """Another physiotherapist's patients and sessions are completely isolated."""
        now = datetime(2026, 12, 2, 12, 0, tzinfo=PROJECT_TIME_ZONE)
        p1 = self._create_patient(self.physio, "mine1", "Mine", sessions_per_week=3)
        p2 = self._create_patient(self.physio2, "theirs1", "Theirs", sessions_per_week=3)

        self._create_session(p2, datetime(2026, 12, 2, 10, 0, tzinfo=PROJECT_TIME_ZONE), "completed")
        self._create_session(p2, datetime(2026, 12, 2, 11, 0, tzinfo=PROJECT_TIME_ZONE), "completed")

        items = list_patients(self.physio, now=now)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], p1.pk)
        self.assertEqual(items[0]["sessions_this_week"], 0)
        self.assertIsNone(items[0]["last_session"])

    def test_query_count_constant_with_sessions_for_1_vs_5_patients(self):
        """GET /api/patients/ uses 2 queries for 1 patient with sessions and for 5 patients with sessions."""
        token = self._token(self.physio)
        now = datetime(2026, 12, 2, 12, 0, tzinfo=PROJECT_TIME_ZONE)

        p1 = self._create_patient(self.physio, "qp1", "Query Patient 1")
        self._create_session(p1, now - timedelta(hours=2), "completed")
        self._create_session(p1, now - timedelta(days=1), "stopped_early")

        with self.assertNumQueries(2):
            res1 = self.client.get(self.endpoint, HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res1.json()["patients"]), 1)

        for i in range(2, 6):
            p = self._create_patient(self.physio, f"qp{i}", f"Query Patient {i}")
            self._create_session(p, now - timedelta(hours=i), "completed")

        with self.assertNumQueries(2):
            res5 = self.client.get(self.endpoint, HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res5.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res5.json()["patients"]), 5)


# =============================================================================
# Stage 6: Patient details (GET /api/patients/<id>/)
# =============================================================================

class PatientDetailTests(TestCase):
    """
    Tests for retrieving a single patient's details (RAD UC-07 steps 3 and 4).
    SDD section 4 getPatientDetails; SDD 3.5 Authorization Enforcement.
    """

    def setUp(self):
        self.client = APIClient()
        self._session_counter = 5000

        self.physio = Physiotherapist.objects.create(
            username="dr_detail_physio",
            full_name="Dr. Detail Physio",
        )
        self.physio.set_password("PhysioPass123!")
        self.physio.save()

        self.physio2 = Physiotherapist.objects.create(
            username="dr_detail_other",
            full_name="Dr. Detail Other",
        )
        self.physio2.set_password("OtherPass123!")
        self.physio2.save()

        self.patient_user = Patient(
            username="detail_pat_user",
            name="Detail Patient User",
            age=30,
            target_muscle="biceps",
            sessions_per_week=3,
            notes="Patient role account for 403 checks.",
        )
        self.patient_user.set_password("PatientPass123!")
        self.patient_user.save()
        Assignment.objects.create(patient=self.patient_user, physiotherapist=self.physio)

        self.other_patient = Patient(
            username="other_detail_pat",
            name="Other Physio Patient",
            age=45,
            target_muscle="deltoids",
            sessions_per_week=4,
            notes="Private note belonging to physio2.",
        )
        self.other_patient.set_password("OtherPatPass123!")
        self.other_patient.save()
        Assignment.objects.create(patient=self.other_patient, physiotherapist=self.physio2)

    def _token(self, user, role="physiotherapist"):
        refresh = RefreshToken()
        refresh["user_id"] = user.pk
        refresh["role"] = role
        return str(refresh.access_token)

    def _detail_url(self, patient_id):
        return reverse("patients:patient-detail", kwargs={"patient_id": str(patient_id)})

    def _create_session(self, patient, date_time, session_status="completed"):
        self._session_counter += 1
        return Session.objects.create(
            session_id=f"00000000-0000-0000-0000-{self._session_counter:012d}",
            patient=patient,
            date_time=date_time,
            duration_seconds=300,
            score=120,
            peak_force=0.55,
            status=session_status,
        )

    def test_own_patient_returns_200_with_exact_12_fields(self):
        """Own patient returns 200 with exactly the 12 detail fields including notes."""
        res = self.client.get(
            self._detail_url(self.patient_user.pk),
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        body = res.json()
        self.assertIn("patient", body)
        patient = body["patient"]

        expected_keys = {
            "id",
            "username",
            "name",
            "age",
            "target_muscle",
            "sessions_per_week",
            "notes",
            "assigned_at",
            "last_session",
            "sessions_this_week",
            "status",
            "low_activity",
        }
        self.assertEqual(set(patient.keys()), expected_keys)
        self.assertEqual(patient["id"], self.patient_user.pk)
        self.assertEqual(patient["notes"], "Patient role account for 403 checks.")

    def test_details_exclude_sensitive_fields(self):
        """Details response never includes password, hash, failed_attempts, or locked_until."""
        res = self.client.get(
            self._detail_url(self.patient_user.pk),
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        patient = res.json()["patient"]

        for forbidden in ("password", "hash", "failed_attempts", "locked_until"):
            self.assertNotIn(forbidden, patient)
        self.assertNotIn(self.patient_user.password, str(res.json()))

    def test_foreign_and_missing_patient_return_identical_404(self):
        """Another physiotherapist's patient and a missing ID return the exact same 404."""
        token = self._token(self.physio)
        res_foreign = self.client.get(
            self._detail_url(self.other_patient.pk),
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        res_missing = self.client.get(
            self._detail_url(999999),
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

        self.assertEqual(res_foreign.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res_missing.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res_foreign.json(), res_missing.json())
        self.assertEqual(
            res_foreign.json(),
            {"error": "not_found", "message": "Patient not found."},
        )

    def test_invalid_and_too_large_ids_return_same_404_without_500(self):
        """Non-numeric, negative, decimal, scientific, and > 32-bit IDs all return 404."""
        token = self._token(self.physio)
        expected_body = {"error": "not_found", "message": "Patient not found."}

        bad_ids = ["abc", "1.5", "-1", "1e3", "0", "+1", "99999999999999999999"]
        for bad_id in bad_ids:
            res = self.client.get(
                self._detail_url(bad_id),
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
            self.assertEqual(
                res.status_code,
                status.HTTP_404_NOT_FOUND,
                f"Expected 404 for id={bad_id}, got {res.status_code}",
            )
            self.assertEqual(res.json(), expected_body)

    def test_detail_auth_and_role_enforced_first(self):
        """Patient token -> 403 (even on missing ID); no token -> 401."""
        # No token -> 401
        res_no_token = self.client.get(self._detail_url(self.patient_user.pk))
        self.assertEqual(res_no_token.status_code, status.HTTP_401_UNAUTHORIZED)

        # Patient token on existing ID -> 403
        patient_token = self._token(self.patient_user, role="patient")
        res_patient_exist = self.client.get(
            self._detail_url(self.patient_user.pk),
            HTTP_AUTHORIZATION=f"Bearer {patient_token}",
        )
        self.assertEqual(res_patient_exist.status_code, status.HTTP_403_FORBIDDEN)

        # Patient token on non-existent ID -> still 403 (role check before lookup)
        res_patient_missing = self.client.get(
            self._detail_url(999999),
            HTTP_AUTHORIZATION=f"Bearer {patient_token}",
        )
        self.assertEqual(res_patient_missing.status_code, status.HTTP_403_FORBIDDEN)

    def test_detail_progress_fields_match_list_for_same_fixed_now(self):
        """Progress fields and timestamps in details match list_patients for the same fixed now."""
        now = datetime(2026, 12, 3, 12, 0, tzinfo=PROJECT_TIME_ZONE)
        self._create_session(self.patient_user, datetime(2026, 12, 1, 10, 0, tzinfo=PROJECT_TIME_ZONE), "completed")
        self._create_session(self.patient_user, datetime(2026, 12, 3, 9, 0, tzinfo=PROJECT_TIME_ZONE), "stopped_early")

        list_item = list_patients(self.physio, now=now)[0]
        detail_item = get_patient_details(self.physio, self.patient_user.pk, now=now)

        for field in (
            "id",
            "username",
            "name",
            "age",
            "target_muscle",
            "sessions_per_week",
            "assigned_at",
            "last_session",
            "sessions_this_week",
            "status",
            "low_activity",
        ):
            self.assertEqual(detail_item[field], list_item[field])

    def test_other_physio_sessions_never_affect_details(self):
        """Sessions of another physiotherapist's patient never affect this patient's details."""
        now = datetime(2026, 12, 3, 12, 0, tzinfo=PROJECT_TIME_ZONE)
        self._create_session(self.other_patient, datetime(2026, 12, 3, 10, 0, tzinfo=PROJECT_TIME_ZONE), "completed")

        detail_item = get_patient_details(self.physio, self.patient_user.pk, now=now)
        self.assertIsNone(detail_item["last_session"])
        self.assertEqual(detail_item["sessions_this_week"], 0)

    def test_detail_runs_constant_two_queries(self):
        """GET /api/patients/<id>/ runs 1 auth lookup + 1 detail query = 2 queries."""
        now = datetime(2026, 12, 3, 12, 0, tzinfo=PROJECT_TIME_ZONE)
        self._create_session(self.patient_user, now - timedelta(hours=2), "completed")
        self._create_session(self.patient_user, now - timedelta(days=1), "stopped_early")

        with self.assertNumQueries(2):
            res = self.client.get(
                self._detail_url(self.patient_user.pk),
                HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
            )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_cache_control_no_store_on_200_and_404(self):
        """Cache-Control: no-store is present on both 200 and 404 detail responses."""
        token = self._token(self.physio)

        res_200 = self.client.get(
            self._detail_url(self.patient_user.pk),
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(res_200.status_code, status.HTTP_200_OK)
        self.assertEqual(res_200.headers.get("Cache-Control"), "no-store")

        res_404 = self.client.get(
            self._detail_url(999999),
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(res_404.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res_404.headers.get("Cache-Control"), "no-store")

    def test_post_to_detail_returns_405(self):
        """POST to /api/patients/<id>/ returns 405 Method Not Allowed for a physiotherapist."""
        res = self.client.post(
            self._detail_url(self.patient_user.pk),
            {},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        self.assertEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


# =============================================================================
# Stage 7: PatientAPI audit logging tests
# =============================================================================

class PatientAuditTests(TestCase):
    """Tests verifying security audit log entries emitted by PatientAPI views."""

    def setUp(self):
        self.client = APIClient()
        self.list_url = reverse("patients:patient-list")

        self.physio = Physiotherapist.objects.create(
            username="dr_pat_audit",
            full_name="Dr. Patient Audit",
        )
        self.physio.set_password("PhysioPass123!")
        self.physio.save()

        self.physio2 = Physiotherapist.objects.create(
            username="dr_pat_audit2",
            full_name="Dr. Patient Audit 2",
        )
        self.physio2.set_password("OtherPass123!")
        self.physio2.save()

        self.foreign_patient = Patient(
            username="foreign_audit",
            name="Foreign Audit",
            age=35,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        self.foreign_patient.set_password("ForeignPass123!")
        self.foreign_patient.save()
        Assignment.objects.create(patient=self.foreign_patient, physiotherapist=self.physio2)

    def _token(self, physio):
        refresh = RefreshToken()
        refresh["user_id"] = physio.pk
        refresh["role"] = "physiotherapist"
        return str(refresh.access_token)

    def _detail_url(self, patient_id):
        return reverse("patients:patient-detail", kwargs={"patient_id": str(patient_id)})

    def test_patient_list_logs_ok(self):
        """GET /api/patients/ logs patient_list ok with physiotherapist id."""
        with self.assertLogs("audit", level="INFO") as cm:
            res = self.client.get(
                self.list_url,
                HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
            )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            cm.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=patient_list result=ok",
        )

    def test_patient_register_logs_ok_and_hides_password(self):
        """POST /api/patients/ 201 logs patient_register ok with new patient id and no password/hash."""
        with self.assertLogs("audit", level="INFO") as cm:
            res = self.client.post(
                self.list_url,
                {
                    "name": "Audit Patient",
                    "age": 24,
                    "target_muscle": "biceps",
                    "sessions_per_week": 3,
                },
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
            )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        new_id = res.data["patient"]["id"]
        raw_pw = res.data["credentials"]["password"]
        db_hash = Patient.objects.get(pk=new_id).password

        self.assertEqual(
            cm.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=patient_register result=ok target=patient:{new_id}",
        )
        self.assertNotIn(raw_pw, str(cm.output))
        self.assertNotIn(db_hash, str(cm.output))

    def test_patient_register_duplicate_logs_duplicate(self):
        """POST /api/patients/ 409 logs patient_register duplicate with existing patient id."""
        payload = {
            "name": "Dup Audit",
            "age": 29,
            "target_muscle": "deltoids",
            "sessions_per_week": 2,
        }
        res1 = self.client.post(
            self.list_url,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        existing_id = res1.data["patient"]["id"]

        with self.assertLogs("audit", level="INFO") as cm:
            res2 = self.client.post(
                self.list_url,
                payload,
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
            )
        self.assertEqual(res2.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            cm.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=patient_register result=duplicate target=patient:{existing_id}",
        )

    def test_patient_register_400_logs_nothing(self):
        """400 validation error does not emit any audit log."""
        with self.assertNoLogs("audit", level="INFO"):
            res = self.client.post(
                self.list_url,
                {"name": "", "age": 0},
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
            )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patient_details_ok_and_not_found_for_foreign_and_missing(self):
        """Details logs ok for own patient, and not_found for both foreign and missing IDs."""
        reg = self.client.post(
            self.list_url,
            {
                "name": "Own Audit",
                "age": 26,
                "target_muscle": "quadriceps",
                "sessions_per_week": 3,
            },
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
        )
        own_id = reg.data["patient"]["id"]
        token = self._token(self.physio)

        with self.assertLogs("audit", level="INFO") as cm_ok:
            res_ok = self.client.get(self._detail_url(own_id), HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res_ok.status_code, status.HTTP_200_OK)
        self.assertEqual(
            cm_ok.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=patient_details result=ok target=patient:{own_id}",
        )

        with self.assertLogs("audit", level="INFO") as cm_foreign:
            res_foreign = self.client.get(
                self._detail_url(self.foreign_patient.pk),
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
        self.assertEqual(res_foreign.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            cm_foreign.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=patient_details result=not_found target=patient:{self.foreign_patient.pk}",
        )

        with self.assertLogs("audit", level="INFO") as cm_missing:
            res_missing = self.client.get(
                self._detail_url(999999),
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
        self.assertEqual(res_missing.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            cm_missing.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=patient_details result=not_found target=patient:999999",
        )

    def test_patient_details_invalid_id_with_newline_logs_target_invalid(self):
        """Non-numeric id like 'abc%0Adef' logs target=patient:invalid without raw text or newline."""
        with self.assertLogs("audit", level="INFO") as cm:
            res = self.client.get(
                "/api/patients/abc%0Adef/",
                HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio)}",
            )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        msg = cm.records[0].getMessage()
        self.assertEqual(
            msg,
            f"user=physiotherapist:{self.physio.pk} action=patient_details result=not_found target=patient:invalid",
        )
        self.assertNotIn("\n", msg)
        self.assertNotIn("abc", msg)
