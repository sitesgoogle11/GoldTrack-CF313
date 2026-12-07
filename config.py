"""Application configuration.

Every secret comes from the environment (.env locally, real env vars in production).
Nothing sensitive is ever hard-coded here.
"""
import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # --- core ---
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-change-me")
    JSON_SORT_KEYS = False

    # --- database: PostgreSQL in production, SQLite out of the box ---
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "instance", "goldtrack.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # --- gold price provider ---
    GOLD_API_KEY = os.getenv("GOLD_API_KEY", "")
    GOLD_API_PROVIDER = os.getenv("GOLD_API_PROVIDER", "auto")  # auto | goldapi | gold-api
    FX_CACHE_SECONDS = int(os.getenv("FX_CACHE_SECONDS", "3600"))
    UPDATE_MINUTES = int(os.getenv("UPDATE_MINUTES", "5"))
    # serverless deployments set this: no long-lived process to host the scheduler
    DISABLE_SCHEDULER = os.getenv("DISABLE_SCHEDULER", "0") == "1"
    # on-demand refresh: a price read fetches a new tick when the stored one is
    # older than this many seconds. This is what keeps the feed live on a host
    # with no background job.
    LAZY_REFRESH = os.getenv("LAZY_REFRESH", "1") == "1"
    LAZY_REFRESH_SECONDS = int(os.getenv("LAZY_REFRESH_SECONDS", "300"))

    # --- sessions / security ---
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB avatar uploads

    # --- CORS: the REST API is consumed by the same origin, but is CORS-ready ---
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

    # --- uploads ---
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER") or os.path.join(BASE_DIR, "static", "uploads")
    ALLOWED_AVATAR_EXT = {"png", "jpg", "jpeg", "webp"}


def _absolute_sqlite(uri: str) -> str:
    """Make a relative SQLite path absolute so it does not depend on the CWD."""
    prefix = "sqlite:///"
    if not uri.startswith(prefix) or uri.startswith("sqlite:////"):
        return uri
    path = uri[len(prefix):]
    if os.path.isabs(path):
        return uri
    return prefix + os.path.join(BASE_DIR, path)


Config.SQLALCHEMY_DATABASE_URI = _absolute_sqlite(Config.SQLALCHEMY_DATABASE_URI)
