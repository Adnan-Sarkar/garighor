import json
import threading
import urllib.request
from urllib.error import HTTPError

from redis import ConnectionError as RedisConnectionError

from app.health import WorkerState, start_health_server
from app.worker import run


def get(server, path):
    host, port = server.server_address[:2]
    try:
        with urllib.request.urlopen(f"http://{host}:{port}{path}", timeout=2) as response:  # noqa: S310
            return response.status, response.read().decode()
    except HTTPError as exc:
        return exc.code, exc.read().decode()


def test_health_ready_and_metrics(redis_fake, consumer, settings):
    state = WorkerState(redis_fake)
    server = start_health_server(state, settings.health_host, 0)
    try:
        assert get(server, "/health") == (200, json.dumps({"status": "ok", "service": "notifier-worker"}))
        assert get(server, "/ready")[0] == 200
        consumer.poll(block_ms=10)
        status, body = get(server, "/metrics")
        assert status == 200
        assert "notifier_receipts_sent_total" in body
        assert "notifier_receipts_pending" in body
        state.shutting_down = True
        assert get(server, "/ready") == (503, json.dumps({"status": "shutting down"}))
    finally:
        server.shutdown()


def test_not_ready_when_redis_is_down(settings):
    class DownRedis:
        def ping(self):
            raise RedisConnectionError("down")

    server = start_health_server(WorkerState(DownRedis()), settings.health_host, 0)
    try:
        assert get(server, "/ready") == (503, json.dumps({"status": "redis unavailable"}))
    finally:
        server.shutdown()


def test_loop_survives_redis_errors_and_stops_on_signal(redis_fake):
    stop = threading.Event()
    calls = []

    class FlakyConsumer:
        def ensure_group(self):
            calls.append("group")

        def poll(self, block_ms):
            calls.append("poll")
            if len(calls) == 2:
                raise RedisConnectionError("down")
            if len(calls) >= 4:
                stop.set()

    state = WorkerState(redis_fake)
    runner = threading.Thread(target=run, args=(FlakyConsumer(), state, stop, 10))
    runner.start()
    runner.join(timeout=10)
    assert not runner.is_alive()
    assert calls[0] == "group"
    assert calls.count("poll") >= 3
