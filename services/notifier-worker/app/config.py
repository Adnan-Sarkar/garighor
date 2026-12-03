import os
import socket
from dataclasses import dataclass
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass(frozen=True)
class Settings:
    redis_host: str
    redis_port: int
    redis_password: str
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    smtp_starttls: bool
    mail_from: str
    site_timezone: str
    consumer_name: str
    max_attempts: int
    retry_after_seconds: int
    health_host: str
    health_port: int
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
    site_timezone = os.environ.get("SITE_TIMEZONE", "UTC").strip()
    try:
        ZoneInfo(site_timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise RuntimeError(f"SITE_TIMEZONE {site_timezone!r} is not a known time zone") from None
    return Settings(
        redis_host=os.environ.get("REDIS_HOST", "127.0.0.1"),
        redis_port=_whole_number("REDIS_PORT", 6379, 1, 65535),
        redis_password=_required("REDIS_PASSWORD"),
        smtp_host=os.environ.get("SMTP_HOST", "127.0.0.1"),
        smtp_port=_whole_number("SMTP_PORT", 1025, 1, 65535),
        smtp_username=os.environ.get("SMTP_USERNAME", ""),
        smtp_password=os.environ.get("SMTP_PASSWORD", ""),
        smtp_starttls=os.environ.get("SMTP_STARTTLS", "false").strip().lower() == "true",
        mail_from=os.environ.get("MAIL_FROM", "GariGhor Parking <receipts@garighor.local>"),
        site_timezone=site_timezone,
        consumer_name=os.environ.get("CONSUMER_NAME", socket.gethostname()),
        max_attempts=_whole_number("MAX_SEND_ATTEMPTS", 5, 1, 50),
        retry_after_seconds=_whole_number("RETRY_AFTER_SECONDS", 30, 1, 3600),
        health_host=os.environ.get("HEALTH_HOST", "127.0.0.1"),
        health_port=_whole_number("HEALTH_PORT", 3005, 1, 65535),
        log_level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    )
