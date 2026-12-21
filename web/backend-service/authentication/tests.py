"""
Tests for the AuthAPI and role-based JWT authentication.

Covers:
1. Login success for physiotherapist and patient (tokens, claims, cookies).
2. Identical 401 responses for wrong password vs unknown username.
3. Lockout after 5 failed attempts (429 response even with correct password).
4. Successful login resets failed_attempts counter.
5. Token refresh (cookie and body) and rejection of blacklisted tokens.
6. Logout blacklisting refresh token and clearing cookie.
7. Token check endpoint (/api/auth/check/) with valid, invalid, expired, and missing tokens.
8. Role-based permission enforcement (IsPhysiotherapist and IsPatient).
"""

from datetime import timedelta
from django.conf import settings
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken

from data_access.models import Patient, Physiotherapist
from authentication.permissions import IsPatient, IsPhysiotherapist


# --- Test-only protected views to verify custom permissions and authentication ---

class PhysioProtectedView(APIView):
    """Temporary test view: accessible only by authenticated physiotherapists."""
    permission_classes = [IsPhysiotherapist]

    def get(self, request):
        return Response({"message": "physio granted", "user_id": request.user.id})


class PatientProtectedView(APIView):
    """Temporary test view: accessible only by authenticated patients."""
    permission_classes = [IsPatient]

    def get(self, request):
        return Response({"message": "patient granted", "user_id": request.user.id})


class AuthAPITests(TestCase):
    """Integration and unit tests for the AuthAPI services."""

    def setUp(self):
        # Clear throttle cache so test runs start with fresh IP rate limits
        cache.clear()

        self.client = APIClient()
        self.factory = APIRequestFactory()

        # Create a sample Physiotherapist
        self.physio = Physiotherapist.objects.create(
            username="dr_smith",
            password="",
            full_name="Dr. Sarah Smith",
        )
        self.physio.set_password("PhysioPass123!")
        self.physio.save()

        # Create a sample Patient
        self.patient = Patient.objects.create(
            username="patient_bob",
            password="",
            name="Bob Jones",
            age=32,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        self.patient.set_password("PatientPass123!")
        self.patient.save()

    # -----------------------------------------------------------------------
    # 1. Login success
    # -----------------------------------------------------------------------
    def test_login_success_physiotherapist(self):
        """
        Physiotherapist login:
        - Returns 200 with access token, role, and user_id.
        - Refresh token is stored in an HttpOnly cookie, NOT in the JSON body.
        - Access token carries the role and user_id claims.
        """
        response = self.client.post(
            reverse("authentication:login"),
            {"username": "dr_smith", "password": "PhysioPass123!", "role": "physiotherapist"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["role"], "physiotherapist")
        self.assertEqual(response.data["user_id"], self.physio.pk)
        self.assertNotIn("refresh", response.data)

        # Verify HttpOnly refresh cookie is present
        self.assertIn("refresh_token", response.cookies)
        cookie = response.cookies["refresh_token"]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Strict")
        self.assertEqual(cookie["path"], "/api/auth/")

        # Verify claims inside the access token
        access = AccessToken(response.data["access"])
        self.assertEqual(access.payload.get("role"), "physiotherapist")
        self.assertEqual(access.payload.get("user_id"), self.physio.pk)

    def test_login_success_patient(self):
        """
        Patient login:
        - Returns 200 with access, refresh, role, and user_id in the JSON body.
        - No refresh cookie is set (Unity game holds tokens in memory).
        """
        response = self.client.post(
            reverse("authentication:login"),
            {"username": "patient_bob", "password": "PatientPass123!", "role": "patient"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["role"], "patient")
        self.assertEqual(response.data["user_id"], self.patient.pk)
        self.assertNotIn("refresh_token", response.cookies)

        # Verify claims inside the access token
        access = AccessToken(response.data["access"])
        self.assertEqual(access.payload.get("role"), "patient")
        self.assertEqual(access.payload.get("user_id"), self.patient.pk)

    # -----------------------------------------------------------------------
    # 2. Wrong credentials & timing attack prevention
    # -----------------------------------------------------------------------
    def test_wrong_password_and_unknown_username_return_identical_401(self):
        """
        Wrong password and unknown username must return the identical 401 body
        so an attacker cannot discover valid usernames.
        """
        # Case A: Real username, wrong password
        res_wrong_pw = self.client.post(
            reverse("authentication:login"),
            {"username": "dr_smith", "password": "WrongPassword!", "role": "physiotherapist"},
            format="json",
        )

        # Case B: Unknown username
        res_unknown_user = self.client.post(
            reverse("authentication:login"),
            {"username": "non_existent_user", "password": "SomePassword!", "role": "physiotherapist"},
            format="json",
        )

        self.assertEqual(res_wrong_pw.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(res_unknown_user.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(res_wrong_pw.data, res_unknown_user.data)
        self.assertEqual(res_wrong_pw.data, {"detail": "Invalid username or password."})

    # -----------------------------------------------------------------------
    # 3. Account lockout
    # -----------------------------------------------------------------------
    def test_five_wrong_attempts_lock_account_and_correct_password_returns_429(self):
        """
        After 5 consecutive failed logins, the account is locked.
        Even entering the correct password must return 429 Too Many Requests.
        """
        for i in range(settings.MAX_FAILED_LOGINS):
            res = self.client.post(
                reverse("authentication:login"),
                {"username": "dr_smith", "password": "WrongPassword!", "role": "physiotherapist"},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Inspect database: failed_attempts should be 5 and locked_until should be set
        self.physio.refresh_from_db()
        self.assertEqual(self.physio.failed_attempts, 5)
        self.assertIsNotNone(self.physio.locked_until)

        # Attempt 6 with the CORRECT password while locked
        res_locked = self.client.post(
            reverse("authentication:login"),
            {"username": "dr_smith", "password": "PhysioPass123!", "role": "physiotherapist"},
            format="json",
        )
        self.assertEqual(res_locked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res_locked.data, {"detail": "Account temporarily locked. Try again later."})

    # -----------------------------------------------------------------------
    # 4. Successful login resets failed attempts
    # -----------------------------------------------------------------------
    def test_successful_login_resets_failed_attempts(self):
        """A successful login must reset failed_attempts to 0 and clear locked_until."""
        # Record 2 failed attempts
        for _ in range(2):
            self.client.post(
                reverse("authentication:login"),
                {"username": "patient_bob", "password": "WrongPassword!", "role": "patient"},
                format="json",
            )

        self.patient.refresh_from_db()
        self.assertEqual(self.patient.failed_attempts, 2)

        # Now login successfully
        res = self.client.post(
            reverse("authentication:login"),
            {"username": "patient_bob", "password": "PatientPass123!", "role": "patient"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        self.patient.refresh_from_db()
        self.assertEqual(self.patient.failed_attempts, 0)
        self.assertIsNone(self.patient.locked_until)

    # -----------------------------------------------------------------------
    # 5. Token refresh and blacklist rotation
    # -----------------------------------------------------------------------
    def test_refresh_works_and_blacklisted_token_fails(self):
        """
        Refreshing delivers a new access token and rotated refresh token.
        Reusing the old blacklisted refresh token must return 401.
        """
        # Login as patient to obtain a refresh token in the body
        login_res = self.client.post(
            reverse("authentication:login"),
            {"username": "patient_bob", "password": "PatientPass123!", "role": "patient"},
            format="json",
        )
        first_refresh = login_res.data["refresh"]

        # Call refresh endpoint
        refresh_res = self.client.post(
            reverse("authentication:refresh"),
            {"refresh": first_refresh},
            format="json",
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_res.data)
        self.assertIn("refresh", refresh_res.data)

        # Attempt to reuse the first refresh token (should be blacklisted now)
        reuse_res = self.client.post(
            reverse("authentication:refresh"),
            {"refresh": first_refresh},
            format="json",
        )
        self.assertEqual(reuse_res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(reuse_res.data, {"detail": "Invalid or expired token."})

    def test_refresh_from_cookie_for_physiotherapist(self):
        """Physiotherapist refresh reads token from cookie and updates the cookie."""
        self.client.post(
            reverse("authentication:login"),
            {"username": "dr_smith", "password": "PhysioPass123!", "role": "physiotherapist"},
            format="json",
        )
        first_cookie = self.client.cookies["refresh_token"].value

        # Call refresh with no body (reads from client cookie); the CSRF header is required
        refresh_res = self.client.post(
            reverse("authentication:refresh"),
            format="json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_res.data)
        new_cookie = self.client.cookies["refresh_token"].value
        self.assertNotEqual(first_cookie, new_cookie)

    # -----------------------------------------------------------------------
    # 5b. CSRF protection on cookie-based endpoints (SDD 3.5 Table 2)
    # -----------------------------------------------------------------------
    def _login_physio_with_cookie(self):
        """Log in as the physiotherapist; the client now holds the refresh cookie."""
        res = self.client.post(
            reverse("authentication:login"),
            {"username": "dr_smith", "password": "PhysioPass123!", "role": "physiotherapist"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        return self.client.cookies["refresh_token"].value

    def test_cookie_refresh_without_csrf_header_returns_403(self):
        """Cookie refresh without X-Requested-With is rejected and the cookie is not rotated."""
        first_cookie = self._login_physio_with_cookie()

        res = self.client.post(reverse("authentication:refresh"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(res.data, {"detail": "CSRF check failed."})
        self.assertNotIn("refresh_token", res.cookies)
        self.assertEqual(self.client.cookies["refresh_token"].value, first_cookie)

        # The original token was not consumed: a proper request still works
        ok = self.client.post(
            reverse("authentication:refresh"),
            format="json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK)

    def test_cookie_logout_without_csrf_header_returns_403(self):
        """Cookie logout without X-Requested-With is rejected; the token stays valid."""
        self._login_physio_with_cookie()

        res = self.client.post(reverse("authentication:logout"), format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(res.data, {"detail": "CSRF check failed."})
        self.assertNotIn("refresh_token", res.cookies)

        # Token was not blacklisted
        ok = self.client.post(
            reverse("authentication:refresh"),
            format="json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK)

    def test_cookie_logout_with_csrf_header_blacklists_and_clears_cookie(self):
        """Cookie logout with the header returns 204, clears the cookie and blacklists the token."""
        token = self._login_physio_with_cookie()

        res = self.client.post(
            reverse("authentication:logout"),
            format="json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(res.cookies["refresh_token"].value, "")

        # Put the old (now blacklisted) token back in the cookie: refresh must fail
        self.client.cookies["refresh_token"] = token
        after = self.client.post(
            reverse("authentication:refresh"),
            format="json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(after.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_body_refresh_and_logout_work_without_csrf_header(self):
        """Body-based requests (Unity game, no cookie) need no header."""
        login_res = self.client.post(
            reverse("authentication:login"),
            {"username": "patient_bob", "password": "PatientPass123!", "role": "patient"},
            format="json",
        )
        self.assertNotIn("refresh_token", self.client.cookies)

        refresh_res = self.client.post(
            reverse("authentication:refresh"),
            {"refresh": login_res.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)

        logout_res = self.client.post(
            reverse("authentication:logout"),
            {"refresh": refresh_res.data["refresh"]},
            format="json",
        )
        self.assertEqual(logout_res.status_code, status.HTTP_204_NO_CONTENT)

    def test_login_unaffected_by_csrf_header_rule(self):
        """Login needs no header, even when a refresh cookie is already present."""
        self._login_physio_with_cookie()
        self.assertIn("refresh_token", self.client.cookies)

        res = self.client.post(
            reverse("authentication:login"),
            {"username": "dr_smith", "password": "PhysioPass123!", "role": "physiotherapist"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)

    def test_physiotherapist_body_refresh_is_refused(self):
        """A physiotherapist refresh token in the JSON body is refused (login-CSRF protection)."""
        physio_token = self._login_physio_with_cookie()
        # Simulate a cross-site form: no cookie, token in the body
        self.client.cookies.clear()

        res = self.client.post(
            reverse("authentication:refresh"),
            {"refresh": physio_token},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(res.data, {"detail": "Invalid or expired token."})
        self.assertNotIn("refresh_token", res.cookies)

    def test_patient_body_refresh_still_works(self):
        """A patient refresh token in the JSON body is accepted without any header."""
        login_res = self.client.post(
            reverse("authentication:login"),
            {"username": "patient_bob", "password": "PatientPass123!", "role": "patient"},
            format="json",
        )
        res = self.client.post(
            reverse("authentication:refresh"),
            {"refresh": login_res.data["refresh"]},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)
        self.assertEqual(res.data["role"], "patient")

    # -----------------------------------------------------------------------
    # 6. Logout service
    # -----------------------------------------------------------------------
    def test_logout_blacklists_refresh_token_and_clears_cookie(self):
        """Logout blacklists the refresh token and clears the cookie."""
        login_res = self.client.post(
            reverse("authentication:login"),
            {"username": "patient_bob", "password": "PatientPass123!", "role": "patient"},
            format="json",
        )
        refresh_token = login_res.data["refresh"]

        # Call logout
        logout_res = self.client.post(
            reverse("authentication:logout"),
            {"refresh": refresh_token},
            format="json",
        )
        self.assertEqual(logout_res.status_code, status.HTTP_204_NO_CONTENT)

        # Refreshing with the blacklisted token must now fail
        res_after_logout = self.client.post(
            reverse("authentication:refresh"),
            {"refresh": refresh_token},
            format="json",
        )
        self.assertEqual(res_after_logout.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_with_missing_or_invalid_token_still_returns_204(self):
        """Logout is idempotent and returns 204 even without credentials."""
        logout_res = self.client.post(
            reverse("authentication:logout"),
            {"refresh": "invalid_gibberish_token"},
            format="json",
        )
        self.assertEqual(logout_res.status_code, status.HTTP_204_NO_CONTENT)

    # -----------------------------------------------------------------------
    # 7. Check token endpoint (/api/auth/check/)
    # -----------------------------------------------------------------------
    def test_check_token_valid(self):
        """Valid access token returns 200 {"valid": True, "role": ..., "user_id": ...}."""
        login_res = self.client.post(
            reverse("authentication:login"),
            {"username": "dr_smith", "password": "PhysioPass123!", "role": "physiotherapist"},
            format="json",
        )
        access_token = login_res.data["access"]

        check_res = self.client.post(
            reverse("authentication:check"),
            HTTP_AUTHORIZATION=f"Bearer {access_token}",
        )
        self.assertEqual(check_res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            check_res.data,
            {"valid": True, "role": "physiotherapist", "user_id": self.physio.pk},
        )

    def test_check_token_missing_header_returns_401(self):
        """Missing Authorization header returns 401 {"valid": False}."""
        check_res = self.client.post(reverse("authentication:check"))
        self.assertEqual(check_res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(check_res.data, {"valid": False})

    def test_check_token_invalid_returns_401(self):
        """Malformed or invalid token returns 401 {"valid": False}."""
        check_res = self.client.post(
            reverse("authentication:check"),
            HTTP_AUTHORIZATION="Bearer totally_invalid_token_payload",
        )
        self.assertEqual(check_res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(check_res.data, {"valid": False})

    def test_check_token_expired_returns_401(self):
        """Expired access token returns 401 {"valid": False}."""
        expired_token = AccessToken()
        expired_token["user_id"] = self.physio.pk
        expired_token["role"] = "physiotherapist"
        # Set expiration in the past
        expired_token.set_exp(lifetime=-timedelta(minutes=1))

        check_res = self.client.post(
            reverse("authentication:check"),
            HTTP_AUTHORIZATION=f"Bearer {str(expired_token)}",
        )
        self.assertEqual(check_res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(check_res.data, {"valid": False})

    # -----------------------------------------------------------------------
    # 8. Role-based permissions (IsPhysiotherapist vs IsPatient)
    # -----------------------------------------------------------------------
    def test_role_permissions_rejected_for_opposite_role(self):
        """
        A physiotherapist token is rejected by an IsPatient endpoint (403),
        and a patient token is rejected by an IsPhysiotherapist endpoint (403).
        """
        # Obtain tokens for both roles
        res_physio = self.client.post(
            reverse("authentication:login"),
            {"username": "dr_smith", "password": "PhysioPass123!", "role": "physiotherapist"},
            format="json",
        )
        physio_access = res_physio.data["access"]

        res_patient = self.client.post(
            reverse("authentication:login"),
            {"username": "patient_bob", "password": "PatientPass123!", "role": "patient"},
            format="json",
        )
        patient_access = res_patient.data["access"]

        # 1. Physio accessing PhysioProtectedView -> 200
        req1 = self.factory.get("/test/physio/", HTTP_AUTHORIZATION=f"Bearer {physio_access}")
        resp1 = PhysioProtectedView.as_view()(req1)
        self.assertEqual(resp1.status_code, status.HTTP_200_OK)

        # 2. Patient accessing PhysioProtectedView -> 403 Forbidden
        req2 = self.factory.get("/test/physio/", HTTP_AUTHORIZATION=f"Bearer {patient_access}")
        resp2 = PhysioProtectedView.as_view()(req2)
        self.assertEqual(resp2.status_code, status.HTTP_403_FORBIDDEN)

        # 3. Patient accessing PatientProtectedView -> 200
        req3 = self.factory.get("/test/patient/", HTTP_AUTHORIZATION=f"Bearer {patient_access}")
        resp3 = PatientProtectedView.as_view()(req3)
        self.assertEqual(resp3.status_code, status.HTTP_200_OK)

        # 4. Physio accessing PatientProtectedView -> 403 Forbidden
        req4 = self.factory.get("/test/patient/", HTTP_AUTHORIZATION=f"Bearer {physio_access}")
        resp4 = PatientProtectedView.as_view()(req4)
        self.assertEqual(resp4.status_code, status.HTTP_403_FORBIDDEN)


# =============================================================================
# Stage 7: Security audit logging tests
# =============================================================================

import logging
from unittest import mock
from django.test import SimpleTestCase
from authentication.audit import AUDIT_LOGGER_NAME, AuditFormatter, audit_event


class AuditHelperTests(SimpleTestCase):
    """Unit tests for authentication/audit.py formatting, sanitization, and safety."""

    def test_audit_event_formats_user_and_target(self):
        """Line format includes user=<role>:<id> action=... result=... target=<type>:<id>."""
        with self.assertLogs(AUDIT_LOGGER_NAME, level="INFO") as cm:
            audit_event("patient_details", "ok", "physiotherapist", 7, "patient", 42)
        self.assertEqual(len(cm.output), 1)
        self.assertIn("user=physiotherapist:7 action=patient_details result=ok target=patient:42", cm.output[0])

    def test_audit_event_unknown_user_when_missing(self):
        """Missing user_role or user_id logs user=unknown."""
        with self.assertLogs(AUDIT_LOGGER_NAME, level="INFO") as cm:
            audit_event("login", "failed")
        self.assertIn("user=unknown action=login result=failed", cm.output[0])

    def test_audit_event_sanitizes_special_characters(self):
        """Newlines, spaces, '=', and '/' are replaced with '?' to stop log injection."""
        with self.assertLogs(AUDIT_LOGGER_NAME, level="INFO") as cm:
            audit_event("bad\nact", "ok=1/2", "physio role", "9\r\n")
        msg = cm.records[0].getMessage()
        self.assertNotIn("\n", msg)
        self.assertNotIn("\r", msg)
        self.assertEqual(msg, "user=physio?role:9?? action=bad?act result=ok?1?2")

    def test_audit_event_truncates_values_over_40_chars(self):
        """Values longer than 40 characters are cut to 40 characters."""
        long_action = "a" * 60
        with self.assertLogs(AUDIT_LOGGER_NAME, level="INFO") as cm:
            audit_event(long_action, "ok")
        msg = cm.records[0].getMessage()
        self.assertIn(f"action={'a' * 40}", msg)
        self.assertNotIn("a" * 41, msg)

    def test_audit_event_never_raises_when_logger_fails(self):
        """If logger.info raises an exception, audit_event catches it silently."""
        with mock.patch.object(logging.getLogger(AUDIT_LOGGER_NAME), "info", side_effect=OSError("disk full")):
            # Should not raise any exception
            audit_event("login", "ok", "patient", 1)

    def test_audit_formatter_utc_timestamp_ends_with_z(self):
        """AuditFormatter outputs a UTC ISO-8601 timestamp ending with literal Z."""
        formatter = AuditFormatter()
        record = logging.LogRecord(
            name=AUDIT_LOGGER_NAME,
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="user=unknown action=login result=failed",
            args=(),
            exc_info=None,
        )
        # Fixed epoch: 2026-12-02T13:52:00Z
        record.created = 1796219520.0
        formatted = formatter.format(record)
        self.assertEqual(formatted, "2026-12-02T13:52:00Z user=unknown action=login result=failed")


class LoginAuditTests(TestCase):
    """Integration tests verifying audit log entries emitted by LoginView."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.login_url = reverse("authentication:login")

        self.physio = Physiotherapist.objects.create(
            username="dr_audit",
            password="",
            full_name="Dr. Audit",
        )
        self.physio.set_password("PhysioAuditPass123!")
        self.physio.save()

        self.patient = Patient.objects.create(
            username="patient_audit",
            password="",
            name="Patient Audit",
            age=28,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        self.patient.set_password("PatientAuditPass123!")
        self.patient.save()

    def test_successful_login_logs_ok_and_hides_secrets_for_both_roles(self):
        """Successful login logs user=<role>:<id> action=login result=ok and never logs tokens or password."""
        with self.assertLogs("audit", level="INFO") as cm_physio:
            res_p = self.client.post(
                self.login_url,
                {"username": "dr_audit", "password": "PhysioAuditPass123!", "role": "physiotherapist"},
                format="json",
            )
        self.assertEqual(res_p.status_code, status.HTTP_200_OK)
        self.assertEqual(
            cm_physio.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=login result=ok",
        )
        self.assertNotIn(res_p.data["access"], str(cm_physio.output))
        self.assertNotIn("PhysioAuditPass123!", str(cm_physio.output))

        with self.assertLogs("audit", level="INFO") as cm_pat:
            res_pat = self.client.post(
                self.login_url,
                {"username": "patient_audit", "password": "PatientAuditPass123!", "role": "patient"},
                format="json",
            )
        self.assertEqual(res_pat.status_code, status.HTTP_200_OK)
        self.assertEqual(
            cm_pat.records[0].getMessage(),
            f"user=patient:{self.patient.pk} action=login result=ok",
        )
        self.assertNotIn(res_pat.data["access"], str(cm_pat.output))
        self.assertNotIn(res_pat.data["refresh"], str(cm_pat.output))
        self.assertNotIn("PatientAuditPass123!", str(cm_pat.output))

    def test_wrong_password_logs_failed_with_user_id(self):
        """Wrong password logs result=failed with the user's role and id, and returns 401."""
        with self.assertLogs("audit", level="INFO") as cm:
            res = self.client.post(
                self.login_url,
                {"username": "dr_audit", "password": "WrongPassword!", "role": "physiotherapist"},
                format="json",
            )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(res.data, {"detail": "Invalid username or password."})
        self.assertEqual(
            cm.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=login result=failed",
        )

    def test_unknown_username_logs_unknown_and_never_logs_typed_username(self):
        """Unknown username logs user=unknown and omits the typed username."""
        typed_user = "secret_nonexistent_user_xyz"
        with self.assertLogs("audit", level="INFO") as cm:
            res = self.client.post(
                self.login_url,
                {"username": typed_user, "password": "SomePassword!", "role": "physiotherapist"},
                format="json",
            )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(res.data, {"detail": "Invalid username or password."})
        self.assertEqual(cm.records[0].getMessage(), "user=unknown action=login result=failed")
        self.assertNotIn(typed_user, str(cm.output))

    def test_fifth_wrong_password_logs_failed_and_account_locked_and_locked_attempt_logs_locked(self):
        """5th wrong attempt logs login failed + account_locked; subsequent attempt logs locked."""
        for _ in range(4):
            res = self.client.post(
                self.login_url,
                {"username": "dr_audit", "password": "Wrong!", "role": "physiotherapist"},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

        with self.assertLogs("audit", level="INFO") as cm_5th:
            res5 = self.client.post(
                self.login_url,
                {"username": "dr_audit", "password": "Wrong!", "role": "physiotherapist"},
                format="json",
            )
        self.assertEqual(res5.status_code, status.HTTP_401_UNAUTHORIZED)
        messages_5th = [r.getMessage() for r in cm_5th.records]
        self.assertEqual(
            messages_5th,
            [
                f"user=physiotherapist:{self.physio.pk} action=login result=failed",
                f"user=physiotherapist:{self.physio.pk} action=account_locked result=ok",
            ],
        )

        # Subsequent attempt while locked -> 429 and result=locked
        with self.assertLogs("audit", level="INFO") as cm_locked:
            res_locked = self.client.post(
                self.login_url,
                {"username": "dr_audit", "password": "PhysioAuditPass123!", "role": "physiotherapist"},
                format="json",
            )
        self.assertEqual(res_locked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(
            cm_locked.records[0].getMessage(),
            f"user=physiotherapist:{self.physio.pk} action=login result=locked",
        )
