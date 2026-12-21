"""
Security audit logging helper (SDD 3.5, Audit logging).

Pure Python standard library only (logging and time) with NO Django imports,
so config/settings.py can reference AuditFormatter safely during startup.
"""

import logging
import time

AUDIT_LOGGER_NAME = "audit"
MAX_FIELD_LENGTH = 40


class AuditFormatter(logging.Formatter):
    """Formats audit records with a UTC ISO-8601 timestamp ending in Z."""

    converter = time.gmtime

    def __init__(self, fmt="%(asctime)s %(message)s", datefmt="%Y-%m-%dT%H:%M:%SZ"):
        super().__init__(fmt=fmt, datefmt=datefmt)


def _sanitize(value):
    """
    Convert a log field to str, replace any character outside A-Z a-z 0-9 _ . -
    with '?', and truncate to 40 characters to prevent log injection.
    """
    text = str(value)[:MAX_FIELD_LENGTH]
    return "".join(
        ch if ("A" <= ch <= "Z" or "a" <= ch <= "z" or "0" <= ch <= "9" or ch in "_.-") else "?"
        for ch in text
    )


def audit_event(
    action,
    result,
    user_role=None,
    user_id=None,
    target_type=None,
    target_id=None,
):
    """
    Log one structured security audit line to the 'audit' logger.

    Format:
      user=<role>:<id> action=<action> result=<result> [target=<type>:<id>]

    Never raises and accepts no parameters for passwords, tokens, usernames,
    IP addresses, or request bodies.
    """
    try:
        if user_role is None or user_id is None:
            user_part = "user=unknown"
        else:
            user_part = f"user={_sanitize(user_role)}:{_sanitize(user_id)}"

        parts = [
            user_part,
            f"action={_sanitize(action)}",
            f"result={_sanitize(result)}",
        ]

        if target_type is not None and target_id is not None:
            parts.append(f"target={_sanitize(target_type)}:{_sanitize(target_id)}")

        logging.getLogger(AUDIT_LOGGER_NAME).info(" ".join(parts))
    except Exception:
        # Audit logging must never break an API request.
        pass
