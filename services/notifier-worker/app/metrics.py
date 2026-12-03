from prometheus_client import CollectorRegistry, Counter, Gauge, ProcessCollector

registry = CollectorRegistry()
ProcessCollector(registry=registry)

receipts_sent = Counter(
    "notifier_receipts_sent_total",
    "Receipt emails sent",
    registry=registry,
)
receipts_skipped = Counter(
    "notifier_receipts_skipped_total",
    "Events skipped because the receipt was already sent",
    registry=registry,
)
send_failures = Counter(
    "notifier_send_failures_total",
    "Failed attempts to send a receipt email",
    registry=registry,
)
receipts_dead = Counter(
    "notifier_receipts_dead_total",
    "Events moved to the dead-letter stream",
    ["reason"],
    registry=registry,
)
receipts_pending = Gauge(
    "notifier_receipts_pending",
    "Events read but not yet acknowledged",
    registry=registry,
)
