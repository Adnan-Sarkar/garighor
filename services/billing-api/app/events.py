import logging
import threading

from psycopg import Error as DatabaseError
from psycopg_pool import PoolTimeout
from redis import RedisError

from .metrics import events_pending, events_published

STREAM = "invoice.paid"
STREAM_MAX_LENGTH = 10000

log = logging.getLogger("billing.events")


def event_fields(invoice: dict) -> dict:
    return {
        "invoice_id": str(invoice["id"]),
        "session_id": str(invoice["session_id"]),
        "plate": invoice["plate"],
        "email": invoice["email"],
        "entered_at": invoice["entered_at"].isoformat(),
        "exited_at": invoice["exited_at"].isoformat(),
        "minutes": str(invoice["minutes"]),
        "amount": str(invoice["amount"]),
        "currency": invoice["currency"],
    }


class Publisher:
    def __init__(self, store, redis_client, interval: float):
        self.store = store
        self.redis = redis_client
        self.interval = interval
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="invoice-publisher", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def wake(self) -> None:
        self._wake.set()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        self._thread.join(timeout=5)

    def publish_pending(self) -> int:
        published = 0
        try:
            for invoice in self.store.pending_events():
                self.redis.xadd(STREAM, event_fields(invoice), maxlen=STREAM_MAX_LENGTH, approximate=True)
                self.store.mark_published([invoice["id"]])
                events_published.inc()
                published += 1
        finally:
            events_pending.set(self.store.count_pending())
        return published

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                count = self.publish_pending()
                if count:
                    log.info("invoice events published", extra={"fields": {"count": count}})
            except (RedisError, DatabaseError, PoolTimeout) as exc:
                log.warning("publishing invoice events failed", extra={"fields": {"reason": type(exc).__name__}})
            self._wake.wait(self.interval)
            self._wake.clear()
