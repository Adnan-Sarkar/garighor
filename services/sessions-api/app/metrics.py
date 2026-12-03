from prometheus_client import CollectorRegistry, Counter, Histogram, ProcessCollector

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
visits_total = Counter(
    "parking_visits_total",
    "Gate actions that completed",
    ["action"],
    registry=registry,
)
upstream_errors = Counter(
    "parking_upstream_errors_total",
    "Calls to other services that failed after retry",
    ["service"],
    registry=registry,
)
