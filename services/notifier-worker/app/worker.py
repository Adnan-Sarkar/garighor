import logging
import signal
import threading
import time

from redis import Redis, RedisError

from .config import load_settings
from .consumer import ReceiptConsumer
from .health import WorkerState, start_health_server
from .logs import setup_logging
from .mailer import SmtpMailer

log = logging.getLogger("notifier")


def run(consumer: ReceiptConsumer, state: WorkerState, stop: threading.Event, block_ms: int = 2000) -> None:
    group_ready = False
    while not stop.is_set():
        try:
            if not group_ready:
                consumer.ensure_group()
                group_ready = True
            consumer.poll(block_ms)
        except RedisError as exc:
            log.warning("redis is not reachable", extra={"fields": {"reason": type(exc).__name__}})
            stop.wait(2)
        state.beat()


def main() -> None:
    settings = load_settings()
    setup_logging(settings.log_level)
    redis_client = Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        password=settings.redis_password,
        socket_timeout=5,
        socket_connect_timeout=2,
        decode_responses=True,
    )
    consumer = ReceiptConsumer(redis_client, SmtpMailer(settings), settings)
    state = WorkerState(redis_client)
    stop = threading.Event()

    def shut_down(signum, _frame):
        log.info("notifier-worker shutting down", extra={"fields": {"signal": signal.Signals(signum).name}})
        state.shutting_down = True
        stop.set()

    signal.signal(signal.SIGTERM, shut_down)
    signal.signal(signal.SIGINT, shut_down)
    server = start_health_server(state, settings.health_host, settings.health_port)
    log.info(
        "notifier-worker started",
        extra={"fields": {"consumer": settings.consumer_name, "health_port": settings.health_port}},
    )
    started = time.monotonic()
    run(consumer, state, stop)
    server.shutdown()
    redis_client.close()
    log.info("notifier-worker stopped", extra={"fields": {"uptime_s": round(time.monotonic() - started)}})


if __name__ == "__main__":
    main()
