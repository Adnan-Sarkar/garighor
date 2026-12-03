from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, ProcessCollector

registry = CollectorRegistry()
ProcessCollector(registry=registry)

http_requests = Counter(
    "http_requests_total",
    "HTTP requests handled",
    ["method", "route", "status"],
    registry=registry,
)
http_duration = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "route", "status"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5),
    registry=registry,
)
invoices_total = Counter(
    "parking_invoices_total",
    "Invoices created",
    registry=registry,
)
revenue_total = Counter(
    "parking_revenue_total",
    "Fees charged, in whole currency units",
    registry=registry,
)
events_published = Counter(
    "parking_invoice_events_published_total",
    "invoice.paid events written to the Redis stream",
    registry=registry,
)
events_pending = Gauge(
    "parking_invoice_events_pending",
    "Invoices with an email that are not yet on the Redis stream",
    registry=registry,
)
