"""
Secrets and production guard tests (Security settings, Stage 6).

SDD 3.5 "Key and secret management": secret key, token signing key and DB credentials
in environment variables; different keys for development and production.
SDD 3.7: if a required value is missing, the backend refuses to start.

Subprocess tests pass variables in the environment (they win over .env). Production
runs use fresh random test keys from production_env(), never the keys in .env.
"""

import jwt
from django.conf import settings
from django.test import SimpleTestCase
from rest_framework_simplejwt.tokens import AccessToken

from config.subprocess_helpers import production_env, run_manage


class ProductionGuardTests(SimpleTestCase):
    def assert_refused(self, env, expected_text):
        code, output = run_manage("check", **env)
        self.assertNotEqual(code, 0, "backend started but should have refused")
        self.assertIn("ImproperlyConfigured", output)
        self.assertIn(expected_text, output)

    def test_valid_production_configuration_starts(self):
        code, output = run_manage("check", "--deploy", **production_env())
        self.assertEqual(code, 0, output)
        self.assertNotIn("ImproperlyConfigured", output)
        # The deploy-only mail check is silenced (the system sends no email)
        self.assertNotIn("mail.E001", output)

    def test_refused_when_allowed_hosts_empty(self):
        self.assert_refused(production_env(ALLOWED_HOSTS=""), "ALLOWED_HOSTS")

    def test_refused_when_allowed_hosts_contains_star(self):
        self.assert_refused(production_env(ALLOWED_HOSTS="example.com,*"), "ALLOWED_HOSTS")

    def test_refused_when_secret_key_is_insecure_dev_key(self):
        env = production_env()
        env["SECRET_KEY"] = "django-insecure-" + env["SECRET_KEY"]
        self.assert_refused(env, "django-insecure-")

    def test_refused_when_jwt_key_equals_secret_key(self):
        env = production_env()
        env["JWT_SIGNING_KEY"] = env["SECRET_KEY"]
        self.assert_refused(env, "JWT_SIGNING_KEY must be different")

    def test_refused_without_jwt_signing_key(self):
        """An empty JWT_SIGNING_KEY refuses to start, even in local development."""
        self.assert_refused(production_env(JWT_SIGNING_KEY=""), "JWT_SIGNING_KEY is empty")
        code, output = run_manage("check", DEBUG="True", USE_HTTPS="False", JWT_SIGNING_KEY="")
        self.assertNotEqual(code, 0)
        self.assertIn("JWT_SIGNING_KEY is empty", output)

    def test_debug_on_skips_production_guards(self):
        """Local development (DEBUG=True) is not blocked by the production-only guards."""
        code, output = run_manage(
            "check",
            DEBUG="True",
            USE_HTTPS="False",
            ALLOWED_HOSTS="",
            SECRET_KEY="django-insecure-local-dev-only-key-for-this-test-0123456789",
        )
        self.assertEqual(code, 0, output)
        self.assertNotIn("ImproperlyConfigured", output)


class SigningKeyTests(SimpleTestCase):
    def test_tokens_signed_with_jwt_signing_key_not_secret_key(self):
        """Tokens verify with JWT_SIGNING_KEY and fail with SECRET_KEY."""
        self.assertEqual(settings.SIMPLE_JWT["SIGNING_KEY"], settings.JWT_SIGNING_KEY)
        raw = str(AccessToken())

        payload = jwt.decode(raw, settings.JWT_SIGNING_KEY, algorithms=["HS256"])
        self.assertEqual(payload["token_type"], "access")

        if settings.SECRET_KEY != settings.JWT_SIGNING_KEY:
            with self.assertRaises(jwt.InvalidSignatureError):
                jwt.decode(raw, settings.SECRET_KEY, algorithms=["HS256"])
