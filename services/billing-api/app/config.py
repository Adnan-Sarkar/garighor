import os
from dataclasses import dataclass

from psycopg.conninfo import make_conninfo


@dataclass(frozen=True)
class Settings:
    database_url: str
    redis_host: str
    redis_port: int
    redis_password: str
    jwt_secret: str
    currency: str
    grace_minutes: int
    first_hour_fee: int
    extra_hour_fee: int
    site_timezone: str
    publish_interval: float
    log_level: str


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable {name}")
    return value


def _whole_number(name: str, default: int, low: int, high: int) -> int:
    raw = os.environ.get(name, str(default))
    if not raw.isdigit() or not low <= int(raw) <= high:
        raise RuntimeError(f"{name} must be a whole number from {low} to {high}")
    return int(raw)


def load_settings() -> Settings:
    jwt_secret = _required("JWT_SECRET")
    if len(jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must be at least 32 characters")
    database_url = make_conninfo(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "billing_db"),
        user=os.environ.get("DB_USER", "billing_app"),
        password=_required("BILLING_DB_PASSWORD"),
    )
    return Settings(
        database_url=database_url,
        redis_host=os.environ.get("REDIS_HOST", "127.0.0.1"),
        redis_port=int(os.environ.get("REDIS_PORT", "6379")),
        redis_password=_required("REDIS_PASSWORD"),
        jwt_secret=jwt_secret,
        currency=os.environ.get("CURRENCY", "BDT").strip().upper(),
        grace_minutes=_whole_number("FEE_GRACE_MINUTES", 10, 0, 120),
        first_hour_fee=_whole_number("FEE_FIRST_HOUR", 30, 0, 100000),
        extra_hour_fee=_whole_number("FEE_EXTRA_HOUR", 20, 0, 100000),
        site_timezone=os.environ.get("SITE_TIMEZONE", "UTC").strip(),
        publish_interval=float(os.environ.get("PUBLISH_INTERVAL_SECONDS", "5")),
        log_level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    )
