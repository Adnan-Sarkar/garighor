import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from redis import RedisError

from .metrics import registry

STALE_AFTER_SECONDS = 30


class WorkerState:
    def __init__(self, redis_client):
        self.redis = redis_client
        self.last_loop = time.monotonic()
        self.shutting_down = False

    def beat(self) -> None:
        self.last_loop = time.monotonic()

    def readiness(self) -> tuple[int, dict]:
        if self.shutting_down:
            return 503, {"status": "shutting down"}
        if time.monotonic() - self.last_loop > STALE_AFTER_SECONDS:
            return 503, {"status": "worker loop is stuck"}
        try:
            self.redis.ping()
        except RedisError:
            return 503, {"status": "redis unavailable"}
        return 200, {"status": "ready"}


def make_handler(state: WorkerState):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/health":
                self.reply(200, "application/json", json.dumps({"status": "ok", "service": "notifier-worker"}))
            elif self.path == "/ready":
                status, body = state.readiness()
                self.reply(status, "application/json", json.dumps(body))
            elif self.path == "/metrics":
                self.reply(200, CONTENT_TYPE_LATEST, generate_latest(registry))
            else:
                self.reply(404, "application/json", json.dumps({"error": "Not found"}))

        def reply(self, status: int, content_type: str, body) -> None:
            data = body if isinstance(body, bytes) else body.encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    return Handler


def start_health_server(state: WorkerState, host: str, port: int) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(state))
    threading.Thread(target=server.serve_forever, name="health-server", daemon=True).start()
    return server
