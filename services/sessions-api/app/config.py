import os
from dataclasses import dataclass

from psycopg.conninfo import make_conninfo


@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    spaces_url: str
    billing_url: str
    upstream_timeout: float
    log_level: str


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable {name}")
    return value


def load_settings() -> Settings:
    jwt_secret = _required("JWT_SECRET")
    if len(jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must be at least 32 characters")
    database_url = make_conninfo(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "sessions_db"),
        user=os.environ.get("DB_USER", "sessions_app"),
        password=_required("SESSIONS_DB_PASSWORD"),
    )
    return Settings(
        database_url=database_url,
        jwt_secret=jwt_secret,
        spaces_url=os.environ.get("SPACES_URL", "http://127.0.0.1:3002").rstrip("/"),
        billing_url=os.environ.get("BILLING_URL", "http://127.0.0.1:3004").rstrip("/"),
        upstream_timeout=float(os.environ.get("UPSTREAM_TIMEOUT_SECONDS", "2")),
        log_level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    )
