import logging
import smtplib

from redis import ResponseError

from .metrics import receipts_dead, receipts_pending, receipts_sent, receipts_skipped, send_failures
from .receipt import InvalidEvent, build_receipt

STREAM = "invoice.paid"
GROUP = "notifier"
DEAD_STREAM = "invoice.paid.dead"
DEAD_MAX_LENGTH = 10000
SENT_KEY = "notifier:sent:{}"
SENT_TTL_SECONDS = 30 * 24 * 3600
LOCK_KEY = "notifier:sending:{}"
LOCK_TTL_SECONDS = 60
BATCH = 10

log = logging.getLogger("notifier.consumer")


class ReceiptConsumer:
    def __init__(self, redis_client, mailer, settings):
        self.redis = redis_client
        self.mailer = mailer
        self.settings = settings
        self.consumer = settings.consumer_name

    def ensure_group(self) -> None:
        try:
            self.redis.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
            log.info("consumer group created", extra={"fields": {"stream": STREAM, "group": GROUP}})
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    def poll(self, block_ms: int = 2000) -> int:
        handled = 0
        _, retries, _ = self.redis.xautoclaim(
            STREAM,
            GROUP,
            self.consumer,
            min_idle_time=self.settings.retry_after_seconds * 1000,
            start_id="0-0",
            count=BATCH,
        )
        for message_id, fields in retries:
            if fields:
                self.handle(message_id, fields)
                handled += 1
        batches = self.redis.xreadgroup(GROUP, self.consumer, {STREAM: ">"}, count=BATCH, block=block_ms)
        for _, messages in batches or []:
            for message_id, fields in messages:
                self.handle(message_id, fields)
                handled += 1
        receipts_pending.set(self.redis.xpending(STREAM, GROUP)["pending"])
        return handled

    def handle(self, message_id: str, fields: dict) -> None:
        invoice_id = fields.get("invoice_id", "")
        context = {"message_id": message_id, "invoice_id": invoice_id}
        try:
            message = build_receipt(fields, self.settings.mail_from, self.settings.site_timezone)
        except InvalidEvent as exc:
            self.dead_letter(message_id, fields, "invalid", str(exc))
            return
        lock = LOCK_KEY.format(invoice_id)
        if not self.redis.set(lock, self.consumer, nx=True, ex=LOCK_TTL_SECONDS):
            log.info("receipt is being sent by another worker", extra={"fields": context})
            return
        if self.redis.exists(SENT_KEY.format(invoice_id)):
            with self.redis.pipeline(transaction=True) as pipe:
                pipe.xack(STREAM, GROUP, message_id)
                pipe.delete(lock)
                pipe.execute()
            receipts_skipped.inc()
            log.info("receipt already sent", extra={"fields": context})
            return
        try:
            self.mailer.send(message)
        except (smtplib.SMTPException, OSError) as exc:
            self.redis.delete(lock)
            send_failures.inc()
            attempts = self.attempts(message_id)
            log.warning(
                "sending receipt failed",
                extra={"fields": {**context, "reason": type(exc).__name__, "attempt": attempts}},
            )
            if attempts >= self.settings.max_attempts:
                self.dead_letter(message_id, fields, "smtp", type(exc).__name__)
            return
        with self.redis.pipeline(transaction=True) as pipe:
            pipe.set(SENT_KEY.format(invoice_id), message_id, ex=SENT_TTL_SECONDS)
            pipe.xack(STREAM, GROUP, message_id)
            pipe.delete(lock)
            pipe.execute()
        receipts_sent.inc()
        log.info(
            "receipt sent", extra={"fields": {**context, "amount": fields["amount"], "currency": fields["currency"]}}
        )

    def attempts(self, message_id: str) -> int:
        entries = self.redis.xpending_range(STREAM, GROUP, min=message_id, max=message_id, count=1)
        return entries[0]["times_delivered"] if entries else 1

    def dead_letter(self, message_id: str, fields: dict, reason: str, detail: str) -> None:
        with self.redis.pipeline(transaction=True) as pipe:
            pipe.xadd(
                DEAD_STREAM,
                {**fields, "source_id": message_id, "reason": reason, "detail": detail},
                maxlen=DEAD_MAX_LENGTH,
                approximate=True,
            )
            pipe.xack(STREAM, GROUP, message_id)
            pipe.execute()
        receipts_dead.labels(reason).inc()
        log.error(
            "receipt moved to dead-letter stream",
            extra={
                "fields": {
                    "message_id": message_id,
                    "invoice_id": fields.get("invoice_id", ""),
                    "reason": reason,
                    "detail": detail,
                }
            },
        )
