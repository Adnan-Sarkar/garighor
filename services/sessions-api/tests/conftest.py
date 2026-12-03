import json
import threading
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient
from psycopg import OperationalError

from app.clients import BillingClient, SpacesClient
from app.config import Settings
from app.main import create_app
from app.store import Checkout, DuplicatePlate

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
    return {"Authorization": f"Bearer {make_token(role)}"}


class FakeCheckout(Checkout):
    def __init__(self, store, visit, now):
        super().__init__(None, visit, now)
        self.store = store

    def finish(self, fee, invoice_id, username):
        self.store.pending = {
            **self.visit,
            "exited_at": self.now,
            "fee": fee,
            "invoice_id": invoice_id,
            "checked_out_by": username,
        }
        return self.store.pending


class FakeStore:
    def __init__(self):
        self.visits = {}
        self.next_id = 1
        self.fail_insert = False
        self.down = False
        self.pending = None
        self.lock = threading.Lock()

    def open(self):
        pass

    def migrate(self):
        pass

    def close(self):
        pass

    def ping(self):
        if self.down:
            raise OperationalError("database down")

    def find_open(self, plate):
        return next((v for v in self.visits.values() if v["plate"] == plate and v["exited_at"] is None), None)

    def create_visit(self, plate, email, username):
        with self.lock:
            if self.fail_insert:
                raise RuntimeError("insert failed")
            if self.find_open(plate):
                raise DuplicatePlate(plate)
            visit = {
                "id": self.next_id,
                "plate": plate,
                "email": email,
                "entered_at": datetime.now(UTC) - timedelta(minutes=95),
                "exited_at": None,
                "fee": None,
                "invoice_id": None,
                "checked_in_by": username,
                "checked_out_by": None,
            }
            self.visits[visit["id"]] = visit
            self.next_id += 1
            return dict(visit)

    @contextmanager
    def checkout(self, plate):
        visit = self.find_open(plate)
        if visit is None:
            yield None
            return
        self.pending = None
        yield FakeCheckout(self, dict(visit), datetime.now(UTC))
        if self.pending:
            self.visits[visit["id"]] = self.pending

    def get(self, visit_id):
        return self.visits.get(visit_id)

    def list(self, status, limit):
        items = sorted(self.visits.values(), key=lambda v: v["id"], reverse=True)
        if status == "open":
            items = [v for v in items if v["exited_at"] is None]
        elif status == "closed":
            items = [v for v in items if v["exited_at"] is not None]
        return items[:limit]


class Upstream:
    def __init__(self):
        self.calls = []
        self.script = {}
        self.free = 10

    def queue(self, path, *results):
        self.script.setdefault(path, []).extend(results)

    def count(self, path):
        return sum(1 for call in self.calls if call.url.path == path)

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        path = request.url.path
        planned = self.script.get(path)
        if planned:
            result = planned.pop(0)
            if isinstance(result, Exception):
                raise result
            return httpx.Response(result, json={"error": "scripted"})
        if path == "/api/v1/spaces/take":
            if self.free == 0:
                return httpx.Response(409, json={"error": "Parking is full"})
            self.free -= 1
            return httpx.Response(200, json={"free": self.free})
        if path == "/api/v1/spaces/release":
            self.free += 1
            return httpx.Response(200, json={"free": self.free})
        if path == "/api/v1/invoices":
            data = json.loads(request.content)
            return httpx.Response(
                201,
                json={"id": 7, "session_id": data["session_id"], "amount": 50, "currency": "BDT", "minutes": 95},
            )
        return httpx.Response(404)


@pytest.fixture
def settings():
    return Settings(
        database_url="postgresql://unused",
        jwt_secret=SECRET,
        spaces_url="http://spaces",
        billing_url="http://billing",
        upstream_timeout=2,
        log_level="WARNING",
    )


@pytest.fixture
def store():
    return FakeStore()


@pytest.fixture
def upstream():
    return Upstream()


@pytest.fixture
def client(settings, store, upstream):
    transport = httpx.MockTransport(upstream.handler)
    spaces = SpacesClient("http://spaces", 2, transport=transport)
    billing = BillingClient("http://billing", 2, transport=transport)
    app = create_app(settings, store=store, spaces=spaces, billing=billing)
    with TestClient(app) as test_client:
        yield test_client
