"""
Tests for SessionAPI Stage 2 (POST /api/sessions/).
"""

from datetime import timedelta, timezone as dt_timezone
import uuid

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from data_access.models import Patient, Physiotherapist, Session


class SessionUploadTests(TestCase):
    """Tests for uploading rehabilitation sessions via POST /api/sessions/."""

    def setUp(self):
        self.client = APIClient()
        self.url = reverse("sessionapi:session-upload")

        self.patient = Patient.objects.create(
            username="session_pat1",
            name="Session Patient One",
            age=30,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        self.patient.set_password("PatientPass123!")
        self.patient.save()

        self.patient2 = Patient.objects.create(
            username="session_pat2",
            name="Session Patient Two",
            age=25,
            target_muscle="forearm",
            sessions_per_week=4,
        )
        self.patient2.set_password("PatientPass123!")
        self.patient2.save()

        self.physio = Physiotherapist.objects.create(
            username="dr_session_physio",
            full_name="Dr. Session Physio",
        )
        self.physio.set_password("PhysioPass123!")
        self.physio.save()

    def _access_token(self, user, role):
        refresh = RefreshToken()
        refresh["user_id"] = user.pk
        refresh["role"] = role
        return str(refresh.access_token)

    def _refresh_token(self, user, role):
        refresh = RefreshToken()
        refresh["user_id"] = user.pk
        refresh["role"] = role
        return str(refresh)

    def _valid_payload(self, **overrides):
        now_iso = (
            (timezone.now() - timedelta(minutes=5))
            .astimezone(dt_timezone.utc)
            .strftime("%Y-%m-%dT%H:%M:%S.1234567Z")
        )
        data = {
            "session_id": str(uuid.uuid4()),
            "date_time": now_iso,
            "duration_seconds": 300,
            "score": 1500,
            "peak_force": 0.82,
            "status": "completed",
        }
        data.update(overrides)
        return data

    # -------------------------------------------------------------------------
    # Access control & HTTP methods
    # -------------------------------------------------------------------------

    def test_no_token_returns_401(self):
        res = self.client.post(self.url, self._valid_payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_garbage_and_refresh_tokens_return_401(self):
        res_bad = self.client.post(
            self.url,
            self._valid_payload(),
            format="json",
            HTTP_AUTHORIZATION="Bearer not.a.valid.token",
        )
        self.assertEqual(res_bad.status_code, status.HTTP_401_UNAUTHORIZED)

        refresh_tok = self._refresh_token(self.patient, "patient")
        res_ref = self.client.post(
            self.url,
            self._valid_payload(),
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {refresh_tok}",
        )
        self.assertEqual(res_ref.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_physio_token_returns_403(self):
        res = self.client.post(
            self.url,
            self._valid_payload(),
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {self._access_token(self.physio, 'physiotherapist')}",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("detail", res.json())

    def test_only_get_and_post_are_allowed(self):
        token = self._access_token(self.patient, "patient")
        for method in ("put", "patch", "delete"):
            res = getattr(self.client, method)(
                self.url,
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
            self.assertEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    # -------------------------------------------------------------------------
    # Success, ownership, idempotency, conflict
    # -------------------------------------------------------------------------

    def test_patient_saves_session_returns_201_and_excludes_internal_ids(self):
        payload = self._valid_payload()
        res = self.client.post(
            self.url,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {self._access_token(self.patient, 'patient')}",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        body = res.json()
        self.assertEqual(
            set(body.keys()),
            {"session_id", "date_time", "duration_seconds", "score", "peak_force", "status", "uploaded_at"},
        )
        self.assertNotIn("id", body)
        self.assertNotIn("patient_id", body)
        self.assertNotIn("patient", body)

        saved = Session.objects.get(session_id=payload["session_id"])
        self.assertEqual(saved.patient_id, self.patient.pk)

    def test_body_patient_id_is_ignored(self):
        payload = self._valid_payload(patient_id=self.patient2.pk, patient=self.patient2.pk)
        res = self.client.post(
            self.url,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {self._access_token(self.patient, 'patient')}",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        saved = Session.objects.get(session_id=payload["session_id"])
        self.assertEqual(saved.patient_id, self.patient.pk)

    def test_uppercase_guid_is_stored_lowercase(self):
        upper_guid = str(uuid.uuid4()).upper()
        res = self.client.post(
            self.url,
            self._valid_payload(session_id=upper_guid),
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {self._access_token(self.patient, 'patient')}",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.json()["session_id"], upper_guid.lower())
        self.assertTrue(Session.objects.filter(session_id=upper_guid.lower()).exists())

    def test_same_session_id_twice_for_same_patient_returns_200(self):
        payload = self._valid_payload()
        token = self._access_token(self.patient, "patient")

        res1 = self.client.post(self.url, payload, format="json", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)

        res2 = self.client.post(self.url, payload, format="json", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(res2.json()["session_id"], payload["session_id"])
        self.assertEqual(Session.objects.filter(session_id=payload["session_id"]).count(), 1)

    def test_same_session_id_from_another_patient_returns_409(self):
        payload = self._valid_payload()
        res1 = self.client.post(
            self.url,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {self._access_token(self.patient, 'patient')}",
        )
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)

        res2 = self.client.post(
            self.url,
            payload,
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {self._access_token(self.patient2, 'patient')}",
        )
        self.assertEqual(res2.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(res2.json()["error"], "session_id_conflict")
        self.assertNotIn(str(self.patient.pk), str(res2.json()))
        self.assertEqual(Session.objects.get(session_id=payload["session_id"]).patient_id, self.patient.pk)

    # -------------------------------------------------------------------------
    # Date/time parsing & validation (400)
    # -------------------------------------------------------------------------

    def test_fractional_digits_0_and_7_and_offset_accepted(self):
        token = self._access_token(self.patient, "patient")
        for dt_str in (
            "2026-12-01T10:15:30Z",
            "2026-12-01T10:15:30.1234567Z",
            "2026-12-01T13:15:30+03:00",
        ):
            res = self.client.post(
                self.url,
                self._valid_payload(date_time=dt_str),
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED, f"Failed for {dt_str}")

    def test_invalid_inputs_return_400(self):
        token = self._access_token(self.patient, "patient")
        future_dt = (timezone.now() + timedelta(days=2)).astimezone(dt_timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Missing fields
        for field in ("session_id", "date_time", "duration_seconds", "score", "peak_force", "status"):
            payload = self._valid_payload()
            del payload[field]
            res = self.client.post(self.url, payload, format="json", HTTP_AUTHORIZATION=f"Bearer {token}")
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn(field, res.json()["errors"])

        invalid_cases = [
            ("session_id", "not-a-guid"),
            ("session_id", uuid.uuid4().hex),  # 32 chars without hyphens
            ("date_time", "2026-12-01T10:15:30"),  # missing time zone
            ("date_time", future_dt),  # > 1 day in the future
            ("date_time", "2026-12-01T10:15:30.12345678Z"),  # 8 fractional digits
            ("duration_seconds", -1),
            ("duration_seconds", 12.5),
            ("duration_seconds", "120"),
            ("duration_seconds", True),
            ("duration_seconds", 86401),
            ("score", -5),
            ("score", 10.5),
            ("score", "100"),
            ("score", False),
            ("score", 10000001),
            ("peak_force", 1.5),
            ("peak_force", -0.1),
            ("peak_force", "0.5"),
            ("peak_force", True),
            ("status", "in_progress"),
            ("status", "invalid"),
        ]

        for field, bad_val in invalid_cases:
            res = self.client.post(
                self.url,
                self._valid_payload(**{field: bad_val}),
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )
            self.assertEqual(
                res.status_code,
                status.HTTP_400_BAD_REQUEST,
                f"Expected 400 for {field}={bad_val}, got {res.status_code}",
            )
            self.assertIn(field, res.json()["errors"])

    def test_non_object_body_returns_400(self):
        token = self._access_token(self.patient, "patient")
        res = self.client.post(
            self.url,
            [1, 2, 3],
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("errors", res.json())


# =============================================================================
# Stage 3: Safe retry and concurrency tests
# =============================================================================

import threading
from unittest import mock
from django.db import DatabaseError, connections
from django.test import TransactionTestCase


class SessionConcurrencyAndRetryTests(TransactionTestCase):
    """
    Tests for simultaneous uploads, idempotent retries with differing payloads,
    and non-swallowing of unexpected database errors.
    """

    def setUp(self):
        self.url = reverse("sessionapi:session-upload")
        self.patient = Patient.objects.create(
            username="conc_pat1",
            name="Concurrency Patient One",
            age=28,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        self.patient.set_password("PatientPass123!")
        self.patient.save()

        self.patient2 = Patient.objects.create(
            username="conc_pat2",
            name="Concurrency Patient Two",
            age=32,
            target_muscle="forearm",
            sessions_per_week=3,
        )
        self.patient2.set_password("PatientPass123!")
        self.patient2.save()

    def _access_token(self, patient):
        refresh = RefreshToken()
        refresh["user_id"] = patient.pk
        refresh["role"] = "patient"
        return str(refresh.access_token)

    def _payload(self, session_id, score=500, peak_force=0.65):
        return {
            "session_id": session_id,
            "date_time": "2026-12-01T10:15:30Z",
            "duration_seconds": 300,
            "score": score,
            "peak_force": peak_force,
            "status": "completed",
        }

    def test_concurrent_same_patient_same_session_id(self):
        """Two threads uploading the same session_id for one patient: one 201, one 200, one row."""
        guid = str(uuid.uuid4())
        token = self._access_token(self.patient)
        barrier = threading.Barrier(2)
        results = []

        def worker():
            try:
                client = APIClient()
                barrier.wait(timeout=10)
                res = client.post(
                    self.url,
                    self._payload(guid),
                    format="json",
                    HTTP_AUTHORIZATION=f"Bearer {token}",
                )
                results.append(res.status_code)
            finally:
                connections.close_all()

        t1 = threading.Thread(target=worker)
        t2 = threading.Thread(target=worker)
        t1.start()
        t2.start()
        t1.join(timeout=15)
        t2.join(timeout=15)

        self.assertEqual(sorted(results), [status.HTTP_200_OK, status.HTTP_201_CREATED])
        self.assertEqual(Session.objects.filter(session_id=guid).count(), 1)

    def test_concurrent_two_patients_same_session_id(self):
        """Two threads for different patients with same session_id: one 201, one 409, one row."""
        guid = str(uuid.uuid4())
        token1 = self._access_token(self.patient)
        token2 = self._access_token(self.patient2)
        barrier = threading.Barrier(2)
        results = {}

        def worker(patient_pk, token):
            try:
                client = APIClient()
                barrier.wait(timeout=10)
                res = client.post(
                    self.url,
                    self._payload(guid),
                    format="json",
                    HTTP_AUTHORIZATION=f"Bearer {token}",
                )
                results[patient_pk] = res.status_code
            finally:
                connections.close_all()

        t1 = threading.Thread(target=worker, args=(self.patient.pk, token1))
        t2 = threading.Thread(target=worker, args=(self.patient2.pk, token2))
        t1.start()
        t2.start()
        t1.join(timeout=15)
        t2.join(timeout=15)

        self.assertEqual(sorted(results.values()), [status.HTTP_201_CREATED, status.HTTP_409_CONFLICT])
        self.assertEqual(Session.objects.filter(session_id=guid).count(), 1)
        winner_pk = next(pk for pk, code in results.items() if code == status.HTTP_201_CREATED)
        self.assertEqual(Session.objects.get(session_id=guid).patient_id, winner_pk)

    def test_repeat_with_different_values_returns_original_and_never_updates(self):
        """A repeat with different score/peak_force returns 200 with original stored values."""
        guid = str(uuid.uuid4())
        token = self._access_token(self.patient)
        client = APIClient()

        res1 = client.post(
            self.url,
            self._payload(guid, score=100, peak_force=0.4),
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)

        res2 = client.post(
            self.url,
            self._payload(guid, score=9999, peak_force=0.99),
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(res2.json()["score"], 100)
        self.assertEqual(res2.json()["peak_force"], 0.4)

        stored = Session.objects.get(session_id=guid)
        self.assertEqual(stored.score, 100)
        self.assertEqual(stored.peak_force, 0.4)

    def test_repeat_after_lost_response_returns_200(self):
        """Sequential retry after a successful upload returns 200 with the stored session."""
        guid = str(uuid.uuid4())
        token = self._access_token(self.patient)
        client = APIClient()

        res1 = client.post(self.url, self._payload(guid), format="json", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)

        res2 = client.post(self.url, self._payload(guid), format="json", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(res2.json()["session_id"], guid)

    def test_unexpected_database_error_is_not_swallowed(self):
        """An unexpected DatabaseError during insert is propagated, not turned into a fake 200."""
        guid = str(uuid.uuid4())
        token = self._access_token(self.patient)
        client = APIClient()

        with mock.patch("sessionapi.services.Session.objects.create", side_effect=DatabaseError("connection lost")):
            with self.assertRaises(DatabaseError):
                client.post(
                    self.url,
                    self._payload(guid),
                    format="json",
                    HTTP_AUTHORIZATION=f"Bearer {token}",
                )


# =============================================================================
# Stage 4: Read-only session history endpoints
# =============================================================================

from datetime import datetime
from data_access.models import Assignment
from progress.calculations import PROJECT_TIME_ZONE


class SessionHistoryTests(TestCase):
    """
    Tests for:
    - Endpoint A: GET /api/sessions/ (game history for patient)
    - Endpoint B: GET /api/patients/<id>/sessions/ (dashboard history for physio)
    """

    def setUp(self):
        self.client = APIClient()
        self.game_url = reverse("sessionapi:session-upload")

        self.physio1 = Physiotherapist.objects.create(
            username="hist_physio1",
            full_name="Dr. History One",
        )
        self.physio1.set_password("PhysioPass123!")
        self.physio1.save()

        self.physio2 = Physiotherapist.objects.create(
            username="hist_physio2",
            full_name="Dr. History Two",
        )
        self.physio2.set_password("PhysioPass123!")
        self.physio2.save()

        self.patient1 = Patient.objects.create(
            username="hist_pat1",
            name="History Patient One",
            age=30,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        self.patient1.set_password("PatientPass123!")
        self.patient1.save()
        Assignment.objects.create(patient=self.patient1, physiotherapist=self.physio1)

        self.patient2 = Patient.objects.create(
            username="hist_pat2",
            name="History Patient Two",
            age=25,
            target_muscle="forearm",
            sessions_per_week=3,
        )
        self.patient2.set_password("PatientPass123!")
        self.patient2.save()
        Assignment.objects.create(patient=self.patient2, physiotherapist=self.physio2)

    def _token(self, user, role):
        refresh = RefreshToken()
        refresh["user_id"] = user.pk
        refresh["role"] = role
        return str(refresh.access_token)

    def _dashboard_url(self, patient_id):
        return reverse("patient-session-history", kwargs={"patient_id": str(patient_id)})

    def _add_session(self, patient, dt_utc, score=100, status_val="completed"):
        return Session.objects.create(
            session_id=str(uuid.uuid4()),
            patient=patient,
            date_time=dt_utc,
            duration_seconds=180,
            score=score,
            peak_force=0.6,
            status=status_val,
        )

    # -------------------------------------------------------------------------
    # Endpoint A: GET /api/sessions/
    # -------------------------------------------------------------------------

    def test_game_history_returns_only_own_sessions_newest_first(self):
        s_old = self._add_session(self.patient1, datetime(2026, 12, 1, 10, 0, tzinfo=dt_timezone.utc), score=10)
        s_new = self._add_session(self.patient1, datetime(2026, 12, 3, 10, 0, tzinfo=dt_timezone.utc), score=20)
        # Other patient's session must never appear
        self._add_session(self.patient2, datetime(2026, 12, 4, 10, 0, tzinfo=dt_timezone.utc), score=99)

        res = self.client.get(
            self.game_url,
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.patient1, 'patient')}",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        sessions = res.json()["sessions"]
        self.assertEqual([s["session_id"] for s in sessions], [s_new.session_id, s_old.session_id])

        expected_keys = {"session_id", "date_time", "duration_seconds", "score", "peak_force", "status", "uploaded_at"}
        for item in sessions:
            self.assertEqual(set(item.keys()), expected_keys)
            self.assertNotIn("id", item)
            self.assertNotIn("patient_id", item)

    def test_game_history_access_and_limit_validation(self):
        # No token -> 401
        self.assertEqual(self.client.get(self.game_url).status_code, status.HTTP_401_UNAUTHORIZED)
        # Physio token -> 403
        res_physio = self.client.get(
            self.game_url,
            HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio1, 'physiotherapist')}",
        )
        self.assertEqual(res_physio.status_code, status.HTTP_403_FORBIDDEN)

        # Valid limit
        for i in range(4):
            self._add_session(self.patient1, datetime(2026, 12, 1 + i, 10, 0, tzinfo=dt_timezone.utc))

        pat_tok = self._token(self.patient1, "patient")
        res_lim = self.client.get(f"{self.game_url}?limit=2", HTTP_AUTHORIZATION=f"Bearer {pat_tok}")
        self.assertEqual(res_lim.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_lim.json()["sessions"]), 2)

        # Bad limits -> 400
        for bad_lim in ("0", "-1", "abc", "501"):
            res_bad = self.client.get(f"{self.game_url}?limit={bad_lim}", HTTP_AUTHORIZATION=f"Bearer {pat_tok}")
            self.assertEqual(res_bad.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("limit", res_bad.json()["errors"])

    # -------------------------------------------------------------------------
    # Endpoint B: GET /api/patients/<id>/sessions/
    # -------------------------------------------------------------------------

    def test_dashboard_history_access_and_uniform_404(self):
        # No token -> 401
        self.assertEqual(
            self.client.get(self._dashboard_url(self.patient1.pk)).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        # Patient token -> 403
        self.assertEqual(
            self.client.get(
                self._dashboard_url(self.patient1.pk),
                HTTP_AUTHORIZATION=f"Bearer {self._token(self.patient1, 'patient')}",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Method not allowed -> 405
        self.assertEqual(
            self.client.post(
                self._dashboard_url(self.patient1.pk),
                {},
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {self._token(self.physio1, 'physiotherapist')}",
            ).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        # Foreign, missing, and non-numeric IDs give identical 404
        phys_tok = self._token(self.physio1, "physiotherapist")
        res_foreign = self.client.get(self._dashboard_url(self.patient2.pk), HTTP_AUTHORIZATION=f"Bearer {phys_tok}")
        res_missing = self.client.get(self._dashboard_url(999999), HTTP_AUTHORIZATION=f"Bearer {phys_tok}")
        res_bad_id = self.client.get(self._dashboard_url("abc"), HTTP_AUTHORIZATION=f"Bearer {phys_tok}")

        for res in (res_foreign, res_missing, res_bad_id):
            self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res_foreign.json(), res_missing.json())
        self.assertEqual(res_foreign.json(), res_bad_id.json())

    def test_dashboard_history_date_range_istanbul_boundaries_and_empty(self):
        phys_tok = self._token(self.physio1, "physiotherapist")
        url = self._dashboard_url(self.patient1.pk)

        # Empty history -> 200 {"sessions": []}
        res_empty = self.client.get(url, HTTP_AUTHORIZATION=f"Bearer {phys_tok}")
        self.assertEqual(res_empty.status_code, status.HTTP_200_OK)
        self.assertEqual(res_empty.json(), {"sessions": []})

        # 2026-12-01 20:59 UTC == 2026-12-01 23:59+03:00 (Dec 1 in Istanbul)
        s_dec1 = self._add_session(self.patient1, datetime(2026, 12, 1, 20, 59, tzinfo=dt_timezone.utc))
        # 2026-12-01 21:30 UTC == 2026-12-02 00:30+03:00 (Dec 2 in Istanbul)
        s_dec2_early = self._add_session(self.patient1, datetime(2026, 12, 1, 21, 30, tzinfo=dt_timezone.utc))
        # 2026-12-03 15:00+03:00 (Dec 3 in Istanbul)
        s_dec3 = self._add_session(self.patient1, datetime(2026, 12, 3, 15, 0, tzinfo=PROJECT_TIME_ZONE))

        # Inclusive from=2026-12-02 & to=2026-12-03 -> includes s_dec2_early and s_dec3, excludes s_dec1
        res_range = self.client.get(f"{url}?from=2026-12-02&to=2026-12-03", HTTP_AUTHORIZATION=f"Bearer {phys_tok}")
        self.assertEqual(res_range.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [s["session_id"] for s in res_range.json()["sessions"]],
            [s_dec3.session_id, s_dec2_early.session_id],
        )

        # from only
        res_from = self.client.get(f"{url}?from=2026-12-03", HTTP_AUTHORIZATION=f"Bearer {phys_tok}")
        self.assertEqual([s["session_id"] for s in res_from.json()["sessions"]], [s_dec3.session_id])

        # to only
        res_to = self.client.get(f"{url}?to=2026-12-01", HTTP_AUTHORIZATION=f"Bearer {phys_tok}")
        self.assertEqual([s["session_id"] for s in res_to.json()["sessions"]], [s_dec1.session_id])

        # Invalid dates & from > to -> 400
        for bad_qs in ("from=bad", "to=2026-02-30", "from=2026-12-05&to=2026-12-01"):
            res_bad = self.client.get(f"{url}?{bad_qs}", HTTP_AUTHORIZATION=f"Bearer {phys_tok}")
            self.assertEqual(res_bad.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("errors", res_bad.json())

    def test_query_count_constant_for_1_vs_20_sessions(self):
        pat_tok = self._token(self.patient1, "patient")
        phys_tok = self._token(self.physio1, "physiotherapist")
        dash_url = self._dashboard_url(self.patient1.pk)

        self._add_session(self.patient1, datetime(2026, 12, 1, 10, 0, tzinfo=dt_timezone.utc))
        with self.assertNumQueries(2):
            self.assertEqual(
                self.client.get(self.game_url, HTTP_AUTHORIZATION=f"Bearer {pat_tok}").status_code,
                status.HTTP_200_OK,
            )
        with self.assertNumQueries(3):
            self.assertEqual(
                self.client.get(dash_url, HTTP_AUTHORIZATION=f"Bearer {phys_tok}").status_code,
                status.HTTP_200_OK,
            )

        for i in range(19):
            self._add_session(self.patient1, datetime(2026, 12, 2, 10, i, tzinfo=dt_timezone.utc))

        with self.assertNumQueries(2):
            res_g = self.client.get(self.game_url, HTTP_AUTHORIZATION=f"Bearer {pat_tok}")
            self.assertEqual(len(res_g.json()["sessions"]), 20)
        with self.assertNumQueries(3):
            res_d = self.client.get(dash_url, HTTP_AUTHORIZATION=f"Bearer {phys_tok}")
            self.assertEqual(len(res_d.json()["sessions"]), 20)

    def test_existing_patient_routes_still_work(self):
        """Verify /api/patients/ and /api/patients/<id>/ still route properly."""
        phys_tok = self._token(self.physio1, "physiotherapist")
        res_list = self.client.get(reverse("patients:patient-list"), HTTP_AUTHORIZATION=f"Bearer {phys_tok}")
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)

        res_detail = self.client.get(
            reverse("patients:patient-detail", kwargs={"patient_id": str(self.patient1.pk)}),
            HTTP_AUTHORIZATION=f"Bearer {phys_tok}",
        )
        self.assertEqual(res_detail.status_code, status.HTTP_200_OK)


# =============================================================================
# Stage 5: Audit logging tests for SessionAPI
# =============================================================================

import logging


class SessionAuditTests(TestCase):
    """Tests verifying security audit log lines emitted by SessionAPI views."""

    def setUp(self):
        self.client = APIClient()
        self.sessions_url = reverse("sessionapi:session-upload")

        self.physio = Physiotherapist.objects.create(
            username="audit_sess_physio",
            full_name="Dr. Audit Session",
        )
        self.physio.set_password("PhysioPass123!")
        self.physio.save()

        self.physio2 = Physiotherapist.objects.create(
            username="audit_sess_physio2",
            full_name="Dr. Audit Session 2",
        )
        self.physio2.set_password("PhysioPass123!")
        self.physio2.save()

        self.patient = Patient.objects.create(
            username="audit_sess_pat1",
            name="Audit Session Patient 1",
            age=30,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        self.patient.set_password("PatientPass123!")
        self.patient.save()
        Assignment.objects.create(patient=self.patient, physiotherapist=self.physio)

        self.patient2 = Patient.objects.create(
            username="audit_sess_pat2",
            name="Audit Session Patient 2",
            age=25,
            target_muscle="forearm",
            sessions_per_week=3,
        )
        self.patient2.set_password("PatientPass123!")
        self.patient2.save()
        Assignment.objects.create(patient=self.patient2, physiotherapist=self.physio2)

    def _token(self, user, role):
        refresh = RefreshToken()
        refresh["user_id"] = user.pk
        refresh["role"] = role
        return str(refresh.access_token)

    def _dashboard_url(self, patient_id):
        return reverse("patient-session-history", kwargs={"patient_id": str(patient_id)})

    def _payload(self, session_id=None, score=777, peak_force=0.654):
        return {
            "session_id": session_id or str(uuid.uuid4()),
            "date_time": "2026-12-01T10:15:30Z",
            "duration_seconds": 300,
            "score": score,
            "peak_force": peak_force,
            "status": "completed",
        }

    def test_upload_audit_created_repeat_conflict_invalid_forbidden(self):
        pat_tok = self._token(self.patient, "patient")
        pat2_tok = self._token(self.patient2, "patient")
        phys_tok = self._token(self.physio, "physiotherapist")
        guid = str(uuid.uuid4())

        # 201 created
        with self.assertLogs("audit", level="INFO") as cm_created:
            res_201 = self.client.post(
                self.sessions_url,
                self._payload(guid),
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {pat_tok}",
            )
        self.assertEqual(res_201.status_code, status.HTTP_201_CREATED)
        msg = cm_created.records[0].getMessage()
        self.assertEqual(
            msg,
            f"user=patient:{self.patient.pk} action=session_upload result=created target=session:{guid}",
        )
        self.assertNotIn(pat_tok, str(cm_created.output))
        self.assertNotIn("777", str(cm_created.output))
        self.assertNotIn("0.654", str(cm_created.output))

        # 200 repeat
        with self.assertLogs("audit", level="INFO") as cm_repeat:
            res_200 = self.client.post(
                self.sessions_url,
                self._payload(guid),
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {pat_tok}",
            )
        self.assertEqual(res_200.status_code, status.HTTP_200_OK)
        self.assertEqual(
            cm_repeat.records[0].getMessage(),
            f"user=patient:{self.patient.pk} action=session_upload result=repeat target=session:{guid}",
        )

        # 409 conflict
        with self.assertLogs("audit", level="INFO") as cm_conflict:
            res_409 = self.client.post(
                self.sessions_url,
                self._payload(guid),
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {pat2_tok}",
            )
        self.assertEqual(res_409.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            cm_conflict.records[0].getMessage(),
            f"user=patient:{self.patient2.pk} action=session_upload result=conflict target=session:{guid}",
        )

        # 400 invalid with injected newline in session_id -> target=session:unknown
        with self.assertLogs("audit", level="INFO") as cm_invalid:
            res_400 = self.client.post(
                self.sessions_url,
                self._payload("bad\nnewline"),
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {pat_tok}",
            )
        self.assertEqual(res_400.status_code, status.HTTP_400_BAD_REQUEST)
        inv_msg = cm_invalid.records[0].getMessage()
        self.assertEqual(
            inv_msg,
            f"user=patient:{self.patient.pk} action=session_upload result=invalid target=session:unknown",
        )
        self.assertNotIn("\n", inv_msg)

        # 403 forbidden (physio token)
        with self.assertLogs("audit", level="INFO") as cm_forb:
            res_403 = self.client.post(
                self.sessions_url,
                self._payload(guid),
                format="json",
                HTTP_AUTHORIZATION=f"Bearer {phys_tok}",
            )
        self.assertEqual(res_403.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            cm_forb.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=session_upload result=forbidden target=session:{guid}",
        )

    def test_history_audit_own_and_dashboard_ok_not_found_invalid(self):
        pat_tok = self._token(self.patient, "patient")
        phys_tok = self._token(self.physio, "physiotherapist")

        # GET /api/sessions/ -> ok
        with self.assertLogs("audit", level="INFO") as cm_own:
            res_own = self.client.get(self.sessions_url, HTTP_AUTHORIZATION=f"Bearer {pat_tok}")
        self.assertEqual(res_own.status_code, status.HTTP_200_OK)
        self.assertEqual(
            cm_own.records[0].getMessage(),
            f"user=patient:{self.patient.pk} action=session_history_own result=ok",
        )

        # GET /api/patients/<own>/sessions/ -> ok
        with self.assertLogs("audit", level="INFO") as cm_dash_ok:
            res_ok = self.client.get(
                self._dashboard_url(self.patient.pk),
                HTTP_AUTHORIZATION=f"Bearer {phys_tok}",
            )
        self.assertEqual(res_ok.status_code, status.HTTP_200_OK)
        self.assertEqual(
            cm_dash_ok.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=patient_sessions_view result=ok target=patient:{self.patient.pk}",
        )

        # GET /api/patients/<foreign>/sessions/ and <missing> -> same result=not_found
        with self.assertLogs("audit", level="INFO") as cm_foreign:
            res_for = self.client.get(
                self._dashboard_url(self.patient2.pk),
                HTTP_AUTHORIZATION=f"Bearer {phys_tok}",
            )
        with self.assertLogs("audit", level="INFO") as cm_missing:
            res_mis = self.client.get(
                self._dashboard_url(999999),
                HTTP_AUTHORIZATION=f"Bearer {phys_tok}",
            )
        self.assertEqual(res_for.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res_mis.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            cm_foreign.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=patient_sessions_view result=not_found target=patient:{self.patient2.pk}",
        )
        self.assertEqual(
            cm_missing.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=patient_sessions_view result=not_found target=patient:999999",
        )

        # Non-numeric with URL-encoded newline -> target=patient:unknown
        with self.assertLogs("audit", level="INFO") as cm_bad_id:
            res_bad_id = self.client.get(
                "/api/patients/abc%0Adef/sessions/",
                HTTP_AUTHORIZATION=f"Bearer {phys_tok}",
            )
        self.assertEqual(res_bad_id.status_code, status.HTTP_404_NOT_FOUND)
        bad_id_msg = cm_bad_id.records[0].getMessage()
        self.assertEqual(
            bad_id_msg,
            f"user=physiotherapist:{self.physio.pk} action=patient_sessions_view result=not_found target=patient:unknown",
        )
        self.assertNotIn("\n", bad_id_msg)

        # 400 invalid query params -> result=invalid
        with self.assertLogs("audit", level="INFO") as cm_dash_inv:
            res_inv = self.client.get(
                f"{self._dashboard_url(self.patient.pk)}?from=bad",
                HTTP_AUTHORIZATION=f"Bearer {phys_tok}",
            )
        self.assertEqual(res_inv.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            cm_dash_inv.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=patient_sessions_view result=invalid target=patient:{self.patient.pk}",
        )

    def test_unauthenticated_401_does_not_log_and_logger_error_does_not_break_request(self):
        with self.assertNoLogs("audit", level="INFO"):
            res_401 = self.client.get(self.sessions_url)
        self.assertEqual(res_401.status_code, status.HTTP_401_UNAUTHORIZED)

        pat_tok = self._token(self.patient, "patient")
        with mock.patch.object(logging.getLogger("audit"), "info", side_effect=OSError("disk full")):
            res_ok = self.client.get(self.sessions_url, HTTP_AUTHORIZATION=f"Bearer {pat_tok}")
        self.assertEqual(res_ok.status_code, status.HTTP_200_OK)
