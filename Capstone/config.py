"""Application configuration loaded from environment variables (.env)."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:  # pragma: no cover - dotenv is listed in requirements.txt
    pass


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


class Config:
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = _int("DB_PORT", 3306)
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "payroll_attendance_db")

    # A random development key keeps sessions working without a committed
    # secret. Set SECRET_KEY explicitly for any shared deployment.
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)

    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() in {"1", "true", "yes"}
    PORT = _int("FLASK_PORT", 5000)

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 3600  # seconds

    DEMO_ADMIN_USERNAME = os.getenv("DEMO_ADMIN_USERNAME", "admin")
    DEMO_ADMIN_PASSWORD = os.getenv("DEMO_ADMIN_PASSWORD", "Admin@123")
    DEMO_EMPLOYEE_USERNAME = os.getenv("DEMO_EMPLOYEE_USERNAME", "employee")
    DEMO_EMPLOYEE_PASSWORD = os.getenv("DEMO_EMPLOYEE_PASSWORD", "Emp@123")
