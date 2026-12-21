"""
Tests for Production preparation, Stage 2: production settings and static files.

- /static/ (Django admin files) is served by WhiteNoise from a temporary STATIC_ROOT,
  filled by a real collectstatic run with the production storage (hashed names).
- A missing /static/ file is a normal 404, never the dashboard's index.html.
- The dashboard (own view, temporary dist folder) still works.
- DATABASE_URL is used when set; the DB_* variables are used when it is not.
  These run manage.py in a subprocess with fake values only (no real secrets).
"""

import json
import secrets
import shutil
import tempfile
from pathlib import Path

from django.core.management import call_command
from django.test import SimpleTestCase, override_settings

from config.subprocess_helpers import run_manage

INDEX_HTML = b'<!doctype html><html><body><div id="root"></div>DASHBOARD-INDEX</body></html>'
ASSET_JS = b"console.log('asset');"
PRODUCTION_STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
ONE_YEAR = 31536000


def body(response):
    if getattr(response, "streaming", False):
        return b"".join(response.streaming_content)
    return response.content


class StaticFilesTests(SimpleTestCase):
    """collectstatic once into a temp STATIC_ROOT; a temp dashboard dist next to it."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.tmp, ignore_errors=True)
        cls.static_root = cls.tmp / "staticfiles"
        cls.dist = cls.tmp / "dist"
        (cls.dist / "assets").mkdir(parents=True)
        (cls.dist / "index.html").write_bytes(INDEX_HTML)
        (cls.dist / "assets" / "app-abc123.js").write_bytes(ASSET_JS)

        overrides = dict(
            STATIC_ROOT=cls.static_root,
            STORAGES=PRODUCTION_STORAGES,
            DASHBOARD_DIST_DIR=cls.dist,
        )
        collect = override_settings(**overrides)
        collect.enable()
        try:
            call_command("collectstatic", interactive=False, verbosity=0)
        finally:
            collect.disable()
        # Enable again so the storage is rebuilt and reads the new manifest.
        cls._override = override_settings(**overrides)
        cls._override.enable()
        cls.addClassCleanup(cls._override.disable)

        manifest = json.loads((cls.static_root / "staticfiles.json").read_text("utf-8"))
        cls.hashed_base_css = manifest["paths"]["admin/css/base.css"]

    def test_collectstatic_wrote_hashed_files(self):
        self.assertNotEqual(self.hashed_base_css, "admin/css/base.css")
        self.assertTrue((self.static_root / self.hashed_base_css).is_file())

    def test_static_file_served_with_long_cache(self):
        response = self.client.get("/static/" + self.hashed_base_css)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("text/css"))
        cache = response["Cache-Control"]
        self.assertIn("immutable", cache)
        max_age = int(cache.split("max-age=")[1].split(",")[0])
        self.assertGreaterEqual(max_age, ONE_YEAR)
        self.assertNotIn(b"DASHBOARD-INDEX", body(response))

    def test_static_file_keeps_security_middleware_headers(self):
        """WhiteNoise sits after SecurityMiddleware, so nosniff is still added."""
        response = self.client.get("/static/" + self.hashed_base_css)
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")

    def test_missing_static_file_is_404_not_index(self):
        for url in (
            "/static/admin/css/does-not-exist.css",
            "/static/does-not-exist.js",
            "/static/",
            "/static",
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 404)
                self.assertNotIn(b"DASHBOARD-INDEX", body(response))

    def test_dashboard_still_works(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"DASHBOARD-INDEX", body(response))
        self.assertEqual(response["Cache-Control"], "no-cache")

        asset = self.client.get("/assets/app-abc123.js")
        self.assertEqual(asset.status_code, 200)
        self.assertEqual(body(asset), ASSET_JS)

    def test_spa_fallback_still_works_for_names_starting_with_static(self):
        """Only the static/ segment is excluded; /statistics is still a dashboard route."""
        for url in ("/patients/17", "/statistics", "/static-help"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"DASHBOARD-INDEX", body(response))


# Reads settings.DATABASES in a subprocess and prints it on one marked line.
PRINT_DB = (
    "import json\n"
    "from django.conf import settings\n"
    "d = settings.DATABASES['default']\n"
    "keys = ('ENGINE', 'NAME', 'USER', 'PASSWORD', 'HOST', 'PORT', 'OPTIONS')\n"
    "print('DBCONF=' + json.dumps({k: d.get(k) for k in keys}, default=str))\n"
)

FAKE_DB_VARS = {
    "DB_NAME": "fake_dbvars_name",
    "DB_USER": "fake_dbvars_user",
    "DB_PASSWORD": "fake_dbvars_password",
    "DB_HOST": "dbvars.example.invalid",
    "DB_PORT": "6543",
}


class DatabaseSettingsTests(SimpleTestCase):
    """Settings are read at start-up, so each case starts manage.py with its own env."""

    def db_config(self, **env):
        base = {
            "DEBUG": "True",
            "USE_HTTPS": "False",
            "SECRET_KEY": secrets.token_urlsafe(50),
            "JWT_SIGNING_KEY": secrets.token_urlsafe(50),
        }
        base.update(FAKE_DB_VARS)
        base.update(env)
        code, output = run_manage("shell", "--no-imports", "-c", PRINT_DB, **base)
        self.assertEqual(code, 0, output)
        line = next(l for l in output.splitlines() if l.startswith("DBCONF="))
        return json.loads(line[len("DBCONF="):])

    def test_database_url_is_used_when_set(self):
        url = (
            "postgres://fake_url_user:fake_url_password@url.example.invalid:5433/"
            "fake_url_name?sslmode=require"
        )
        db = self.db_config(DATABASE_URL=url)
        self.assertEqual(db["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(db["NAME"], "fake_url_name")
        self.assertEqual(db["USER"], "fake_url_user")
        self.assertEqual(db["PASSWORD"], "fake_url_password")
        self.assertEqual(db["HOST"], "url.example.invalid")
        self.assertEqual(str(db["PORT"]), "5433")
        self.assertEqual(db["OPTIONS"].get("sslmode"), "require")

    def test_db_vars_are_used_when_database_url_is_not_set(self):
        """An empty DATABASE_URL counts as not set (it also overrides any value in .env)."""
        db = self.db_config(DATABASE_URL="")
        self.assertEqual(db["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(db["NAME"], FAKE_DB_VARS["DB_NAME"])
        self.assertEqual(db["USER"], FAKE_DB_VARS["DB_USER"])
        self.assertEqual(db["PASSWORD"], FAKE_DB_VARS["DB_PASSWORD"])
        self.assertEqual(db["HOST"], FAKE_DB_VARS["DB_HOST"])
        self.assertEqual(str(db["PORT"]), FAKE_DB_VARS["DB_PORT"])
        self.assertNotIn("sslmode", db["OPTIONS"])
