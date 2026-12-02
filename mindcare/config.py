"""Central configuration. Values come from environment variables / .env."""
import os
from datetime import timedelta

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class Config:
    APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
    DEBUG = _bool("FLASK_DEBUG", False)

    SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
    FIELD_ENCRYPTION_KEY = os.getenv("FIELD_ENCRYPTION_KEY", "").strip()

    DB_BACKEND = os.getenv("DB_BACKEND", "mysql").strip().lower()
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "mental_wellness")
    SQLITE_PATH = os.getenv("SQLITE_PATH", os.path.join(BASE_DIR, "instance", "mindcare.sqlite3"))

    SESSION_COOKIE_NAME = "mindcare_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", False)
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=int(os.getenv("SESSION_MINUTES", "30")))
    MAX_CONTENT_LENGTH = 64 * 1024  # no request body larger than 64 KB

    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

    # Login throttling
    LOGIN_MAX_FAILS_PER_EMAIL = 5
    LOGIN_MAX_FAILS_PER_IP = 25
    LOGIN_WINDOW_MINUTES = 15

    # Display times in India Standard Time (UTC+5:30). Stored in UTC.
    DISPLAY_UTC_OFFSET_MINUTES = int(os.getenv("DISPLAY_UTC_OFFSET_MINUTES", "330"))

    SKIP_MODEL_WARMUP = False
