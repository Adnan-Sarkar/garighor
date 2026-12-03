import math
import threading
from datetime import UTC, date, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from psycopg import OperationalError
from redis import ConnectionError as RedisConnectionError

from app.config import Settings
from app.fees import Tariff, fee_for, parked_minutes
from app.main import create_app

SECRET = "test-secret-that-is-at-least-32-characters"
ISSUER = "garighor-users-api"


def make_token(role="caretaker", username="gate1", secret=SECRET, issuer=ISSUER, expires_in=3600):
    now = datetime.now(UTC)
    claims = {
        "sub": "2",
        "username": username,
        "role": role,
        "iss": issuer,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
    }
    return jwt.encode(claims, secret, algorithm="HS256")


def auth(role="caretaker"):
    return {"Authorization": f"Bearer {make_token(role, username=role)}"}


def visit(session_id=1, minutes=95, email="driver@example.com"):
    exited = datetime(2026, 12, 3, 10, 0, tzinfo=UTC)
    entered = exited - timedelta(minutes=minutes)
    return {
        "session_id": session_id,
        "plate": "DHA 11-2233",
        "email": email,
        "entered_at": entered.isoformat(),
        "exited_at": exited.isoformat(),
    }


class FakeStore:
    def __init__(self):
        self.invoices = {}
        self.current = Tariff("BDT", 10, 30, 20)
        self.down = False
        self.lock = threading.Lock()

    def open(self):
        pass

    def close(self):
        pass

    def migrate(self, seed, timezone):
        pass

    def ping(self):
        if self.down:
            raise OperationalError("database down")

    def tariff(self):
        return self.current

    def set_tariff(self, tariff):
        self.current = tariff
        return tariff

    def create_invoice(self, data, username):
        with self.lock:
            for invoice in self.invoices.values():
                if invoice["session_id"] == data["session_id"]:
                    return invoice, False
            minutes = parked_minutes(data["entered_at"], data["exited_at"])
            invoice = {
                "id": len(self.invoices) + 1,
                "session_id": data["session_id"],
                "plate": data["plate"],
                "email": data["email"],
                "entered_at": data["entered_at"],
                "exited_at": data["exited_at"],
                "minutes": minutes,
                "amount": fee_for(minutes, self.current),
                "currency": self.current.currency,
                "created_at": datetime.now(UTC),
                "published": False,
            }
            self.invoices[invoice["id"]] = invoice
            return invoice, True

    def today(self, timezone):
        return date(2026, 12, 3)

    def list_for_day(self, day, timezone, limit):
        return sorted(self.invoices.values(), key=lambda i: i["id"], reverse=True)[:limit]

    def summary_for_day(self, day, timezone):
        items = list(self.invoices.values())
        average = math.floor(sum(i["minutes"] for i in items) / len(items) + 0.5) if items else 0
        return {"invoices": len(items), "revenue": sum(i["amount"] for i in items), "average_minutes": average}

    def revenue_by_day(self, start, end, timezone):
        days = {}
        for invoice in self.invoices.values():
            day = invoice["created_at"].date()
            if start <= day <= end:
                row = days.setdefault(day, {"day": day, "invoices": 0, "revenue": 0})
                row["invoices"] += 1
                row["revenue"] += invoice["amount"]
        return [days[day] for day in sorted(days)]

    def pending_events(self, limit=100):
        return [i for i in self.invoices.values() if i["email"] and not i["published"]][:limit]

    def count_pending(self):
        return len(self.pending_events())

    def mark_published(self, invoice_ids):
        for invoice_id in invoice_ids:
            self.invoices[invoice_id]["published"] = True


class FakeRedis:
    def __init__(self):
        self.entries = []
        self.down = False

    def xadd(self, stream, fields, maxlen=None, approximate=True):
        if self.down:
            raise RedisConnectionError("redis down")
        self.entries.append((stream, fields))
        return f"{len(self.entries)}-0"

    def close(self):
        pass


@pytest.fixture
def settings():
    return Settings(
        database_url="postgresql://unused",
        redis_host="127.0.0.1",
        redis_port=6379,
        redis_password="unused",
        jwt_secret=SECRET,
        currency="BDT",
        grace_minutes=10,
        first_hour_fee=30,
        extra_hour_fee=20,
        site_timezone="Asia/Dhaka",
        publish_interval=60,
        log_level="WARNING",
    )


@pytest.fixture
def store():
    return FakeStore()


@pytest.fixture
def redis_fake():
    return FakeRedis()


@pytest.fixture
def client(settings, store, redis_fake):
    app = create_app(settings, store=store, redis_client=redis_fake)
    with TestClient(app) as test_client:
        yield test_client
