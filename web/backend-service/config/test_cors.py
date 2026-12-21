"""
CORS tests (Security settings, Stage 2).

SDD 3.5 Table 2: CORS is restricted to the dashboard's origin.
The allowed origins are pinned with override_settings, so these tests do not
depend on the CORS_ALLOWED_ORIGINS value in the local environment.

No database access is needed: the requests either fail before reaching the
database (405 / 404) or are answered by the CORS middleware itself (preflight).
"""

from django.test import SimpleTestCase, override_settings

ALLOWED_ORIGIN = "http://localhost:5173"
UNKNOWN_ORIGIN = "http://evil.example"
API_URL = "/api/auth/login/"


@override_settings(CORS_ALLOWED_ORIGINS=[ALLOWED_ORIGIN])
class CorsTests(SimpleTestCase):
    def test_allowed_origin_gets_allow_origin_header(self):
        """An allowed origin receives Access-Control-Allow-Origin with its own value."""
        # GET on the login endpoint returns 405, but CORS headers are still added.
        response = self.client.get(API_URL, HTTP_ORIGIN=ALLOWED_ORIGIN)
        self.assertEqual(response.headers.get("Access-Control-Allow-Origin"), ALLOWED_ORIGIN)

    def test_unknown_origin_gets_no_allow_origin_header(self):
        """An origin that is not in the list receives no Access-Control-Allow-Origin."""
        response = self.client.get(API_URL, HTTP_ORIGIN=UNKNOWN_ORIGIN)
        self.assertNotIn("Access-Control-Allow-Origin", response.headers)

    def test_preflight_from_allowed_origin(self):
        """A preflight OPTIONS request from an allowed origin succeeds and allows POST."""
        response = self.client.options(
            API_URL,
            HTTP_ORIGIN=ALLOWED_ORIGIN,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("Access-Control-Allow-Origin"), ALLOWED_ORIGIN)
        self.assertIn("POST", response.headers.get("Access-Control-Allow-Methods", ""))

    def test_preflight_from_unknown_origin_is_not_allowed(self):
        """A preflight from an unknown origin gets no Access-Control-Allow-Origin."""
        response = self.client.options(
            API_URL,
            HTTP_ORIGIN=UNKNOWN_ORIGIN,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        )
        self.assertNotIn("Access-Control-Allow-Origin", response.headers)

    def test_non_api_path_gets_no_cors_headers(self):
        """CORS_URLS_REGEX limits CORS to /api/: other paths get no CORS header."""
        response = self.client.get("/not-an-api-path/", HTTP_ORIGIN=ALLOWED_ORIGIN)
        self.assertNotIn("Access-Control-Allow-Origin", response.headers)

    def test_allow_all_origins_and_credentials_are_off(self):
        """Never allow all origins; credentials are not enabled (same-origin dashboard)."""
        from django.conf import settings

        self.assertFalse(settings.CORS_ALLOW_ALL_ORIGINS)
        self.assertFalse(getattr(settings, "CORS_ALLOW_CREDENTIALS", False))
