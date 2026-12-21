"""
Tests for serving the built dashboard from Django (Serve dashboard from backend, Stage 1).

Every test uses a temporary dist folder, never the real build. No database access
is needed (same approach as test_security_headers.py).
"""

import shutil
import tempfile
from pathlib import Path

from django.test import SimpleTestCase, override_settings

from config.test_security_headers import EXPECTED_CSP

INDEX_HTML = b'<!doctype html><html><body><div id="root"></div>DASHBOARD-INDEX</body></html>'
ASSET_JS = b"console.log('asset');"
SECRET = b"SECRET-OUTSIDE-DIST"


class DashboardTestBase(SimpleTestCase):
    """Builds tmp/dist (index.html, assets/app-abc123.js) and tmp/secret.txt outside it."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.dist = self.tmp / "dist"
        (self.dist / "assets").mkdir(parents=True)
        (self.dist / "index.html").write_bytes(INDEX_HTML)
        (self.dist / "assets" / "app-abc123.js").write_bytes(ASSET_JS)
        (self.dist / "favicon.svg").write_bytes(b"<svg/>")
        (self.tmp / "secret.txt").write_bytes(SECRET)
        override = override_settings(DASHBOARD_DIST_DIR=self.dist)
        override.enable()
        self.addCleanup(override.disable)

    def body(self, response):
        if getattr(response, "streaming", False):
            return b"".join(response.streaming_content)
        return response.content


class DashboardServingTests(DashboardTestBase):
    def test_index_served_at_root(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"DASHBOARD-INDEX", self.body(response))
        self.assertTrue(response["Content-Type"].startswith("text/html"))

    def test_index_has_no_cache_header(self):
        response = self.client.get("/")
        self.assertEqual(response["Cache-Control"], "no-cache")

    def test_spa_fallback_on_client_route(self):
        for url in ("/patients/1", "/login", "/patients/17/sessions"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"DASHBOARD-INDEX", self.body(response))
                self.assertEqual(response["Cache-Control"], "no-cache")

    def test_asset_has_long_immutable_cache(self):
        response = self.client.get("/assets/app-abc123.js")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.body(response), ASSET_JS)
        self.assertEqual(response["Cache-Control"], "public, max-age=31536000, immutable")
        self.assertTrue(response["Content-Type"].startswith("text/javascript"))

    def test_other_root_file_served_with_no_cache(self):
        response = self.client.get("/favicon.svg")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/svg+xml")
        self.assertEqual(response["Cache-Control"], "no-cache")

    def test_missing_asset_is_404_not_index(self):
        for url in ("/assets/missing-xyz.js", "/assets/", "/assets"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 404)
                self.assertNotIn(b"DASHBOARD-INDEX", self.body(response))

    def test_head_allowed_post_refused(self):
        self.assertEqual(self.client.head("/").status_code, 200)
        self.assertEqual(self.client.post("/patients/1").status_code, 405)

    def test_dashboard_keeps_security_headers(self):
        """The existing CSP and headers also apply to the dashboard (not changed here)."""
        response = self.client.get("/")
        self.assertEqual(response["Content-Security-Policy"], EXPECTED_CSP)
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["X-Frame-Options"], "DENY")


class PathTraversalTests(DashboardTestBase):
    TRAVERSAL_URLS = [
        "/assets/../settings.py",
        "/assets/../../secret.txt",
        "/../secret.txt",
        "/assets/%2e%2e/%2e%2e/secret.txt",
        "/%2e%2e/secret.txt",
        "/assets/%2E%2E/%2E%2E/secret.txt",
        "/..%2fsecret.txt",
        "/assets/..%2f..%2fsecret.txt",
        "/assets/..%5c..%5csecret.txt",
        "/..%5csecret.txt",
        "/assets/%252e%252e/%252e%252e/secret.txt",
        "/index.html%00.js",
    ]

    def test_traversal_never_returns_outside_files(self):
        for url in self.TRAVERSAL_URLS:
            with self.subTest(url=url):
                response = self.client.get(url)
                body = self.body(response)
                self.assertNotIn(SECRET, body)
                self.assertIn(response.status_code, (400, 404))

    def test_absolute_path_is_refused(self):
        """An absolute path (drive letter or leading slash) never escapes dist."""
        secret = str(self.tmp / "secret.txt").replace("\\", "/")
        for url in ("/" + secret, "//" + secret.lstrip("/")):
            with self.subTest(url=url):
                body = self.body(self.client.get(url))
                self.assertNotIn(SECRET, body)

    def test_view_refuses_dotdot_directly(self):
        """Same check without the test client, in case a client normalises the URL."""
        from django.test import RequestFactory

        from config.dashboard import serve_dashboard

        request = RequestFactory().get("/")
        for path in ("../secret.txt", "assets/../../secret.txt", "assets\\..\\..\\secret.txt"):
            with self.subTest(path=path):
                response = serve_dashboard(request, path=path)
                self.assertEqual(response.status_code, 404)
                self.assertNotIn(SECRET, self.body(response))


class ApiAndAdminUnchangedTests(DashboardTestBase):
    def test_api_still_routed_to_api(self):
        response = self.client.get("/api/auth/login/")
        self.assertEqual(response.status_code, 405)  # login view, GET not allowed
        self.assertNotIn(b"DASHBOARD-INDEX", self.body(response))

    def test_unknown_api_url_is_404_not_index(self):
        for url in ("/api/does-not-exist/", "/api", "/api/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 404)
                self.assertNotIn(b"DASHBOARD-INDEX", self.body(response))

    def test_admin_login_still_works(self):
        response = self.client.get("/admin/login/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"DASHBOARD-INDEX", self.body(response))

    def test_admin_without_slash_still_redirects(self):
        response = self.client.get("/admin")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/admin/")


@override_settings(DASHBOARD_DIST_DIR=Path(tempfile.gettempdir()) / "emg-no-such-dist-folder")
class MissingDistTests(SimpleTestCase):
    def test_dashboard_returns_clear_404(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 404)
        self.assertIn(b"npm run build", response.content)

    def test_api_unaffected_when_dist_missing(self):
        self.assertEqual(self.client.get("/api/auth/login/").status_code, 405)
        self.assertEqual(self.client.get("/admin/login/").status_code, 200)
