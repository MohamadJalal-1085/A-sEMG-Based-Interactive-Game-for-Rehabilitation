"""
Security header tests (Security settings, Stage 3).

SDD 3.5 Table 2 (XSS): Content-Security-Policy header.
X-Content-Type-Options, X-Frame-Options and Referrer-Policy are set explicitly
as a project decision (not named in the SDD).

No database access is needed: the API request fails with 405 before any query,
and the admin login page is rendered for an anonymous user.
"""

import re

from django.test import SimpleTestCase

API_URL = "/api/auth/login/"
ADMIN_LOGIN_URL = "/admin/login/"

EXPECTED_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


class SecurityHeadersTests(SimpleTestCase):
    def test_api_response_has_security_headers(self):
        """An API response carries CSP, nosniff, X-Frame-Options and Referrer-Policy."""
        response = self.client.get(API_URL)
        self.assertEqual(response.headers.get("Content-Security-Policy"), EXPECTED_CSP)
        self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(response.headers.get("Referrer-Policy"), "same-origin")

    def test_admin_login_page_still_works(self):
        """The Django admin login page returns 200 under the strict policy."""
        response = self.client.get(ADMIN_LOGIN_URL)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("Content-Security-Policy"), EXPECTED_CSP)

    def test_admin_login_page_has_no_inline_scripts(self):
        """Every <script> on the admin login page loads from a src (allowed by script-src 'self')."""
        response = self.client.get(ADMIN_LOGIN_URL)
        html = response.content.decode()
        script_tags = re.findall(r"<script\b[^>]*>", html)
        for tag in script_tags:
            self.assertIn("src=", tag, f"Inline script found: {tag}")
