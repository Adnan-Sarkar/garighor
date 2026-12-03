import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from app.fees import Tariff
from app.store import Store

DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="TEST_DATABASE_URL not set")

SEED = Tariff("BDT", 10, 30, 20)


@pytest.fixture
def pg():
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS pytest CASCADE")
        conn.execute("CREATE SCHEMA pytest")
    store = Store(make_conninfo(DATABASE_URL, options="-c search_path=pytest"))
    store.open()
    store.migrate(SEED, "Asia/Dhaka")
    store.migrate(Tariff("USD", 0, 1, 1), "Asia/Dhaka")
    yield store
    store.close()
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute("DROP SCHEMA pytest CASCADE")


def visit(session_id, minutes=95, email="driver@example.com"):
    exited = datetime.now(UTC)
    return {
        "session_id": session_id,
        "plate": "DHA 11-2233",
        "email": email,
        "entered_at": exited - timedelta(minutes=minutes),
        "exited_at": exited,
    }


def test_seed_runs_once(pg):
    assert pg.tariff() == SEED


def test_invoice_uses_the_tariff(pg):
    invoice, created = pg.create_invoice(visit(1, minutes=95), "gate1")
    assert created
    assert (invoice["minutes"], invoice["amount"], invoice["currency"]) == (95, 50, "BDT")


def test_concurrent_requests_for_one_visit_make_one_invoice(pg):
    def attempt(_):
        return pg.create_invoice(visit(7), "gate1")

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(attempt, range(20)))
    assert sum(1 for _, created in results if created) == 1
    assert len({invoice["id"] for invoice, _ in results}) == 1


def test_events_wait_until_published(pg):
    pg.create_invoice(visit(1), "gate1")
    pg.create_invoice(visit(2, email=None), "gate1")
    pending = pg.pending_events()
    assert [i["session_id"] for i in pending] == [1]
    pg.mark_published([pending[0]["id"]])
    assert pg.count_pending() == 0


def test_day_summary(pg):
    pg.create_invoice(visit(1, minutes=95), "gate1")
    pg.create_invoice(visit(2, minutes=30), "gate1")
    today = pg.today("Asia/Dhaka")
    assert pg.summary_for_day(today, "Asia/Dhaka") == {"invoices": 2, "revenue": 80, "average_minutes": 63}
    assert len(pg.list_for_day(today, "Asia/Dhaka", 10)) == 2


def test_revenue_by_day(pg):
    pg.create_invoice(visit(1, minutes=95), "gate1")
    pg.create_invoice(visit(2, minutes=30), "gate1")
    today = pg.today("Asia/Dhaka")
    rows = pg.revenue_by_day(today - timedelta(days=6), today, "Asia/Dhaka")
    assert rows == [{"day": today, "invoices": 2, "revenue": 80}]
    assert pg.revenue_by_day(today + timedelta(days=1), today + timedelta(days=2), "Asia/Dhaka") == []


def test_owner_tariff_change(pg):
    pg.set_tariff(Tariff("BDT", 0, 40, 25))
    invoice, _ = pg.create_invoice(visit(3, minutes=61), "gate1")
    assert invoice["amount"] == 65
