"""
Helpers for tests that start manage.py in a subprocess (Security settings, Stages 5-6).

Not a test module itself. django-environ's read_env() uses setdefault, so variables
passed here win over the values in .env. Production-mode runs get their own random
keys, so the tests do not depend on (or reveal) the keys in .env.
"""

import os
import secrets
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


def production_env(**overrides):
    """A valid production configuration with fresh test-only keys, plus overrides."""
    env = {
        "DEBUG": "False",
        "USE_HTTPS": "True",
        "ALLOWED_HOSTS": "testserver",
        "SECRET_KEY": secrets.token_urlsafe(50),
        "JWT_SIGNING_KEY": secrets.token_urlsafe(50),
    }
    env.update(overrides)
    return env


def run_manage(*args, **env_overrides):
    """Run manage.py with extra environment variables; return (exit code, stdout + stderr)."""
    env = os.environ.copy()
    env.update(env_overrides)
    result = subprocess.run(
        [sys.executable, "manage.py", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return result.returncode, result.stdout + result.stderr
