import logging
import re
import time
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from psycopg import OperationalError
from psycopg_pool import PoolTimeout
from pydantic import AwareDatetime, BaseModel, Field
from redis import Redis
from starlette.concurrency import run_in_threadpool

from .auth import Staff, staff_from_request
from .config import Settings, load_settings
from .errors import ApiError
from .events import Publisher
from .fees import Tariff
from .logs import setup_logging
from .metrics import http_duration, http_requests, invoices_total, registry, revenue_total
from .store import Store

log = logging.getLogger("billing")

CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
MAX_RANGE_DAYS = 366


class InvoiceRequest(BaseModel):
    session_id: int = Field(ge=1, le=2**63 - 1)
    plate: str = Field(min_length=2, max_length=20)
    email: str | None = Field(default=None, max_length=254)
    entered_at: AwareDatetime
    exited_at: AwareDatetime


class TariffRequest(BaseModel):
    currency: str
    grace_minutes: int = Field(ge=0, le=120)
    first_hour_fee: int = Field(ge=0, le=100000)
    extra_hour_fee: int = Field(ge=0, le=100000)


def owner_from_request(request: Request) -> Staff:
    staff = staff_from_request(request)
    if staff.role != "owner":
        raise ApiError(403, "Only the owner can do this")
    return staff


def tariff_view(tariff: Tariff) -> dict:
    return {
        "currency": tariff.currency,
        "grace_minutes": tariff.grace_minutes,
        "first_hour_fee": tariff.first_hour_fee,
        "extra_hour_fee": tariff.extra_hour_fee,
    }


def create_app(settings: Settings | None = None, store=None, redis_client=None) -> FastAPI:
    settings = settings or load_settings()
    setup_logging(settings.log_level)
    store = store or Store(settings.database_url)
    redis_client = redis_client or Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        password=settings.redis_password,
        socket_timeout=2,
        socket_connect_timeout=2,
        decode_responses=True,
    )
    publisher = Publisher(store, redis_client, settings.publish_interval)
    seed = Tariff(settings.currency, settings.grace_minutes, settings.first_hour_fee, settings.extra_hour_fee)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await run_in_threadpool(store.open)
        await run_in_threadpool(store.migrate, seed, settings.site_timezone)
        publisher.start()
        log.info("billing-api started")
        yield
        app.state.shutting_down = True
        log.info("billing-api shutting down")
        await run_in_threadpool(publisher.stop)
        redis_client.close()
        await run_in_threadpool(store.close)

    app = FastAPI(title="GariGhor billing-api", version="1.0.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.shutting_down = False
    app.state.publisher = publisher

    @app.middleware("http")
    async def observe(request: Request, call_next):
        started = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            route = request.scope.get("route")
            path = route.path if route else "unmatched"
            elapsed = time.perf_counter() - started
            http_requests.labels(request.method, path, str(status)).inc()
            http_duration.labels(request.method, path, str(status)).observe(elapsed)
            if path not in ("/health", "/ready", "/metrics"):
                fields = {"method": request.method, "route": path, "status": status, "ms": round(elapsed * 1000, 1)}
                log.info("request", extra={"fields": fields})

    @app.exception_handler(ApiError)
    async def api_error(_: Request, exc: ApiError):
        return JSONResponse({"error": exc.message}, status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def invalid_body(_: Request, exc: RequestValidationError):
        return JSONResponse({"error": "Request is not valid"}, status_code=400)

    @app.exception_handler(OperationalError)
    @app.exception_handler(PoolTimeout)
    async def database_down(_: Request, exc: Exception):
        log.error("database error", extra={"fields": {"reason": type(exc).__name__}})
        return JSONResponse({"error": "Database is not available. Try again in a moment."}, status_code=503)

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "billing-api"}

    @app.get("/ready")
    def ready():
        if app.state.shutting_down:
            return JSONResponse({"status": "shutting down"}, status_code=503)
        try:
            store.ping()
        except (OperationalError, PoolTimeout):
            return JSONResponse({"status": "database unavailable"}, status_code=503)
        return {"status": "ready"}

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    @app.post("/api/v1/invoices")
    def create_invoice(body: InvoiceRequest, request: Request, response: Response):
        staff = staff_from_request(request)
        if body.exited_at < body.entered_at:
            raise ApiError(400, "Exit time is before entry time")
        visit = body.model_dump()
        visit["email"] = (body.email or "").strip().lower() or None
        invoice, created = store.create_invoice(visit, staff.username)
        if created:
            invoices_total.inc()
            revenue_total.inc(invoice["amount"])
            log.info(
                "invoice created",
                extra={
                    "fields": {
                        "invoice_id": invoice["id"],
                        "session_id": invoice["session_id"],
                        "amount": invoice["amount"],
                    }
                },
            )
            if invoice["email"]:
                publisher.wake()
        response.status_code = 201 if created else 200
        return invoice

    @app.get("/api/v1/invoices")
    def list_invoices(
        request: Request,
        day: Annotated[date | None, Query(alias="date")] = None,
        limit: Annotated[int, Query(ge=1, le=500)] = 100,
    ):
        owner_from_request(request)
        day = day or store.today(settings.site_timezone)
        return {"date": day, "items": store.list_for_day(day, settings.site_timezone, limit)}

    @app.get("/api/v1/invoices/summary")
    def summary(request: Request, day: Annotated[date | None, Query(alias="date")] = None):
        owner_from_request(request)
        day = day or store.today(settings.site_timezone)
        tariff = store.tariff()
        return {"date": day, "currency": tariff.currency, **store.summary_for_day(day, settings.site_timezone)}

    @app.get("/api/v1/invoices/daily")
    def daily(
        request: Request,
        start: Annotated[date, Query(alias="from")],
        end: Annotated[date, Query(alias="to")],
    ):
        owner_from_request(request)
        if end < start:
            raise ApiError(400, "The end date is before the start date")
        if (end - start).days >= MAX_RANGE_DAYS:
            raise ApiError(400, f"Choose at most {MAX_RANGE_DAYS} days")
        rows = store.revenue_by_day(start, end, settings.site_timezone)
        items = [{"date": row["day"], "invoices": row["invoices"], "revenue": row["revenue"]} for row in rows]
        return {"from": start, "to": end, "currency": store.tariff().currency, "items": items}

    @app.get("/api/v1/tariff")
    def get_tariff(request: Request):
        staff_from_request(request)
        return tariff_view(store.tariff())

    @app.put("/api/v1/tariff")
    def put_tariff(body: TariffRequest, request: Request):
        owner = owner_from_request(request)
        currency = body.currency.strip().upper()
        if not CURRENCY_PATTERN.match(currency):
            raise ApiError(400, "Currency must be a 3-letter code such as BDT")
        tariff = store.set_tariff(Tariff(currency, body.grace_minutes, body.first_hour_fee, body.extra_hour_fee))
        log.info("tariff changed", extra={"fields": {"by": owner.username, **tariff_view(tariff)}})
        return tariff_view(tariff)

    return app
