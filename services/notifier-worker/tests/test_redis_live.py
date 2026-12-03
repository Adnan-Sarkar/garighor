import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from conftest import FakeMailer, event, publish
from redis import Redis

from app.consumer import GROUP, STREAM, ReceiptConsumer

REDIS_URL = os.environ.get("TEST_REDIS_URL")
pytestmark = pytest.mark.skipif(not REDIS_URL, reason="TEST_REDIS_URL not set")


@pytest.fixture
def live():
    client = Redis.from_url(REDIS_URL, decode_responses=True)
    if client.connection_pool.connection_kwargs.get("db", 0) == 0:
        pytest.skip("use a spare Redis database such as /15 for this test")
    client.flushdb()
    yield client
    client.flushdb()
    client.close()


def test_real_redis_round_trip(live, settings):
    mailer = FakeMailer()
    worker = ReceiptConsumer(live, mailer, settings)
    worker.ensure_group()
    publish(live, event(1))
    publish(live, event(1))
    publish(live, event(2))
    worker.poll(block_ms=100)
    assert len(mailer.sent) == 2
    assert live.xpending(STREAM, GROUP)["pending"] == 0


def test_two_workers_never_send_the_same_event(live, settings):
    mailer = FakeMailer()
    workers = [ReceiptConsumer(live, mailer, replace(settings, consumer_name=f"w{i}")) for i in range(2)]
    workers[0].ensure_group()
    for invoice_id in range(1, 41):
        publish(live, event(invoice_id))
        publish(live, event(invoice_id))
    with ThreadPoolExecutor(max_workers=2) as pool:
        for _ in range(5):
            list(pool.map(lambda w: w.poll(block_ms=100), workers))
    subjects = [m["Subject"] for m in mailer.sent]
    assert len(subjects) == 40
    assert len(set(subjects)) == 40
    assert live.xpending(STREAM, GROUP)["pending"] == 0
