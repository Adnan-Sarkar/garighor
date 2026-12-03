import os
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from app.store import DuplicatePlate, Store

DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="TEST_DATABASE_URL not set")


@pytest.fixture
def pg():
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS pytest CASCADE")
        conn.execute("CREATE SCHEMA pytest")
    store = Store(make_conninfo(DATABASE_URL, options="-c search_path=pytest"))
    store.open()
    store.migrate()
    store.migrate()
    yield store
    store.close()
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute("DROP SCHEMA pytest CASCADE")


def test_one_open_visit_per_plate(pg):
    pg.create_visit("DHA-1", None, "gate1")
    with pytest.raises(DuplicatePlate):
        pg.create_visit("DHA-1", None, "gate1")


def test_concurrent_check_in_of_the_same_plate(pg):
    def attempt(_):
        try:
            pg.create_visit("RUSH-1", None, "gate1")
            return "ok"
        except DuplicatePlate:
            return "duplicate"

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(attempt, range(30)))
    assert results.count("ok") == 1
    assert results.count("duplicate") == 29


def test_checkout_closes_the_visit(pg):
    visit = pg.create_visit("DHA-2", "a@b.co", "gate1")
    with pg.checkout("DHA-2") as checkout:
        closed = checkout.finish(40, "inv-1", "gate1")
    assert closed["id"] == visit["id"]
    assert closed["exited_at"] >= closed["entered_at"]
    assert pg.find_open("DHA-2") is None
    assert pg.get(visit["id"])["fee"] == 40


def test_checkout_rolls_back_on_error(pg):
    pg.create_visit("DHA-3", None, "gate1")
    with pytest.raises(RuntimeError), pg.checkout("DHA-3") as checkout:
        checkout.finish(40, "inv-2", "gate1")
        raise RuntimeError("billing failed")
    assert pg.find_open("DHA-3") is not None


def test_concurrent_checkout_closes_once(pg):
    pg.create_visit("DHA-4", None, "gate1")

    def attempt(_):
        with pg.checkout("DHA-4") as checkout:
            if checkout is None:
                return "none"
            checkout.finish(40, "inv-3", "gate1")
            return "closed"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(8)))
    assert results.count("closed") == 1


def test_list_filters(pg):
    pg.create_visit("A-1", None, "gate1")
    pg.create_visit("B-2", None, "gate1")
    with pg.checkout("A-1") as checkout:
        checkout.finish(20, "inv-4", "gate1")
    assert [v["plate"] for v in pg.list("open", 10)] == ["B-2"]
    assert [v["plate"] for v in pg.list("closed", 10)] == ["A-1"]
    assert len(pg.list("all", 10)) == 2
