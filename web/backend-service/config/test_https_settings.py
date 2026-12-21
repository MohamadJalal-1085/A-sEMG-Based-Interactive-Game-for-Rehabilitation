"""
HTTPS settings tests (Security settings, Stage 5).

SDD 3.5 "Data in transit": HTTPS, HTTP redirected to HTTPS, HSTS enabled.
SDD 3.5 Authentication: refresh cookie is HttpOnly, Secure and SameSite.
SDD 3.7: the backend serves only HTTPS and refuses to start on a wrong configuration.

The deploy-check tests start `manage.py` in a subprocess with variables set in its
environment. django-environ's read_env() uses setdefault, so these process
variables win over the values in .env. No database is used.
"""

from django.http import HttpResponse
from django.test import SimpleTestCase, override_settings

from authentication.views import REFRESH_COOKIE_NAME, _set_refresh_cookie
from config.subprocess_helpers import production_env, run_manage

HTTPS_WARNINGS = ["security.W004", "security.W008", "security.W012", "security.W016", "security.W018"]


class DeployCheckTests(SimpleTestCase):
    def test_deploy_check_clears_https_warnings_when_use_https_on(self):
        """With USE_HTTPS=True and DEBUG=False, check --deploy no longer reports W004/W008/W012/W016/W018."""
        _, output = run_manage("check", "--deploy", **production_env())
        self.assertNotIn("ImproperlyConfigured", output)
        for warning_id in HTTPS_WARNINGS:
            self.assertNotIn(warning_id, output, f"{warning_id} still reported")

    def test_startup_refused_when_debug_off_and_https_off(self):
        """Production guard: DEBUG=False with USE_HTTPS=False stops the backend from starting."""
        code, output = run_manage("check", **production_env(USE_HTTPS="False"))
        self.assertNotEqual(code, 0)
        self.assertIn("ImproperlyConfigured", output)
        self.assertIn("USE_HTTPS", output)

    def test_local_development_still_starts(self):
        """Local development (DEBUG=True, USE_HTTPS=False) is not affected by the guard."""
        code, output = run_manage("check", USE_HTTPS="False", DEBUG="True")
        self.assertEqual(code, 0, output)
        self.assertNotIn("ImproperlyConfigured", output)


class RefreshCookieFlagTests(SimpleTestCase):
    def _cookie(self):
        response = HttpResponse()
        _set_refresh_cookie(response, "token-value")
        return response.cookies[REFRESH_COOKIE_NAME]

    @override_settings(USE_HTTPS=True)
    def test_cookie_secure_and_strict_when_https_on(self):
        cookie = self._cookie()
        self.assertTrue(cookie["secure"])
        self.assertEqual(cookie["samesite"], "Strict")
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["path"], "/api/auth/")
        self.assertEqual(cookie["max-age"], 1800)

    @override_settings(USE_HTTPS=False)
    def test_cookie_not_secure_when_https_off(self):
        cookie = self._cookie()
        self.assertFalse(cookie["secure"])
        self.assertEqual(cookie["samesite"], "Strict")
        self.assertTrue(cookie["httponly"])
