"""Application configuration."""

from __future__ import annotations

import os


def _as_bool(value, default=True):
    if value is None:
        return default
    return str(value).strip().lower() not in {"0", "false", "no", "off"}


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-only-change-me")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _as_bool(os.getenv("SESSION_COOKIE_SECURE"), False)
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
    HA_REQUEST_TIMEOUT = float(os.getenv("HA_REQUEST_TIMEOUT", "15"))
    HA_WS_COMMAND_TIMEOUT = float(os.getenv("HA_WS_COMMAND_TIMEOUT", "15"))
    HA_VERIFY_SSL = _as_bool(os.getenv("HA_VERIFY_SSL"), True)
    JSON_SORT_KEYS = False

