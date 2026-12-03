import logging
import re
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from psycopg import OperationalError
from psycopg_pool import PoolTimeout
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from .auth import staff_from_request
from .clients import BillingClient, SpacesClient
from .config import Settings, load_settings
from .errors import ApiError, UpstreamError
from .logs import setup_logging
from .metrics import http_duration, http_requests, registry, visits_total
from .store import DuplicatePlate, Store

log = logging.getLogger("sessions")

PLATE_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9 -]{1,19}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SERVICE_NAMES = {"spaces": "Spaces", "billing": "Billing"}


class CheckIn(BaseModel):
    plate: str
    email: str | None = None


class CheckOut(BaseModel):
    plate: str


def normalize_plate(raw: str) -> str:
    plate = " ".join(raw.upper().split())
    if not PLATE_PATTERN.match(plate):
        raise ApiError(400, "Plate must be 2-20 letters, digits, spaces or dashes")
    return plate


def normalize_email(raw: str | None) -> str | None:
    if raw is None or not raw.strip():
        return None
    email = raw.strip().lower()
    if len(email) > 254 or not EMAIL_PATTERN.match(email):
        raise ApiError(400, "Email address is not valid")
    return email


def release_after_failure(spaces: SpacesClient, token: str, plate: str) -> None:
    try:
        spaces.release(token)
    except UpstreamError:
        log.error("space could not be freed after a failed check-in", extra={"fields": {"plate": plate}})


def create_app(settings: Settings | None = None, store=None, spaces=None, billing=None) -> FastAPI:
    settings = settings or load_settings()
    setup_logging(settings.log_level)
    store = store or Store(settings.database_url)
    spaces = spaces or SpacesClient(settings.spaces_url, settings.upstream_timeout)
    billing = billing or BillingClient(settings.billing_url, settings.upstream_timeout)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await run_in_threadpool(store.open)
        await run_in_threadpool(store.migrate)
        log.info("sessions-api started")
        yield
        app.state.shutting_down = True
        log.info("sessions-api shutting down")
        spaces.close()
        billing.close()
        await run_in_threadpool(store.close)

    app = FastAPI(title="GariGhor sessions-api", version="1.0.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.shutting_down = False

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

    @app.exception_handler(UpstreamError)
    async def upstream_error(_: Request, exc: UpstreamError):
        name = SERVICE_NAMES.get(exc.service, exc.service)
        return JSONResponse({"error": f"{name} service is not responding. Try again in a moment."}, status_code=503)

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
        return {"status": "ok", "service": "sessions-api"}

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

    @app.post("/api/v1/sessions/check-in", status_code=201)
    def check_in(body: CheckIn, request: Request):
        staff = staff_from_request(request)
        plate = normalize_plate(body.plate)
        email = normalize_email(body.email)
        if store.find_open(plate):
            raise ApiError(409, "This car is already inside")
        if not spaces.take(staff.token):
            raise ApiError(409, "Parking is full")
        try:
            visit = store.create_visit(plate, email, staff.username)
        except DuplicatePlate:
            release_after_failure(spaces, staff.token, plate)
            raise ApiError(409, "This car is already inside") from None
        except Exception:
            log.exception("saving the visit failed", extra={"fields": {"plate": plate}})
            release_after_failure(spaces, staff.token, plate)
            raise ApiError(503, "Could not save the visit. Try again in a moment.") from None
        visits_total.labels("check_in").inc()
        log.info("car checked in", extra={"fields": {"visit_id": visit["id"], "plate": plate}})
        return visit

    @app.post("/api/v1/sessions/check-out")
    def check_out(body: CheckOut, request: Request):
        staff = staff_from_request(request)
        plate = normalize_plate(body.plate)
        with store.checkout(plate) as checkout:
            if checkout is None:
                raise ApiError(404, "No car with this plate is inside")
            invoice = billing.create_invoice(staff.token, checkout.visit, checkout.now)
            spaces.release(staff.token)
            visit = checkout.finish(invoice["amount"], str(invoice["id"]), staff.username)
        visits_total.labels("check_out").inc()
        log.info("car checked out", extra={"fields": {"visit_id": visit["id"], "plate": plate, "fee": visit["fee"]}})
        return {**visit, "minutes": invoice["minutes"], "currency": invoice["currency"]}

    @app.get("/api/v1/sessions")
    def list_sessions(
        request: Request,
        status: str = Query("all", pattern="^(all|open|closed)$"),
        limit: int = Query(50, ge=1, le=500),
    ):
        staff_from_request(request)
        return {"items": store.list(status, limit)}

    @app.get("/api/v1/sessions/{visit_id}")
    def get_session(request: Request, visit_id: int = Path(ge=1, le=2**63 - 1)):
        staff_from_request(request)
        visit = store.get(visit_id)
        if visit is None:
            raise ApiError(404, "Visit not found")
        return visit

    return app
