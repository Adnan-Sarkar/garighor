import logging

import httpx

from .errors import ApiError, UpstreamError
from .metrics import upstream_errors

log = logging.getLogger("sessions.clients")

NOT_SENT = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)


class ServiceClient:
    def __init__(self, name: str, base_url: str, timeout: float, transport=None):
        self.name = name
        self.http = httpx.Client(base_url=base_url, timeout=timeout, transport=transport)

    def call(self, method: str, path: str, token: str, json=None, idempotent=False) -> httpx.Response:
        headers = {"authorization": f"Bearer {token}"}
        for attempt in (1, 2):
            context = {"upstream": self.name, "path": path, "attempt": attempt}
            try:
                response = self.http.request(method, path, headers=headers, json=json)
            except httpx.TransportError as exc:
                retry = idempotent or isinstance(exc, NOT_SENT)
                log.warning(
                    "upstream call failed",
                    extra={"fields": {**context, "reason": type(exc).__name__}},
                )
                if retry and attempt == 1:
                    continue
                break
            if response.status_code == 503 or (idempotent and response.status_code >= 500):
                log.warning(
                    "upstream returned an error",
                    extra={"fields": {**context, "status": response.status_code}},
                )
                if attempt == 1:
                    continue
                break
            if response.status_code in (401, 403):
                raise ApiError(response.status_code, "Not allowed")
            return response
        upstream_errors.labels(self.name).inc()
        raise UpstreamError(self.name)

    def close(self) -> None:
        self.http.close()


class SpacesClient(ServiceClient):
    def __init__(self, base_url: str, timeout: float, transport=None):
        super().__init__("spaces", base_url, timeout, transport)

    def take(self, token: str) -> bool:
        response = self.call("POST", "/api/v1/spaces/take", token)
        if response.status_code == 409:
            return False
        if response.is_success:
            return True
        raise UpstreamError(self.name)

    def release(self, token: str) -> None:
        response = self.call("POST", "/api/v1/spaces/release", token)
        if response.is_success or response.status_code == 409:
            return
        raise UpstreamError(self.name)


class BillingClient(ServiceClient):
    def __init__(self, base_url: str, timeout: float, transport=None):
        super().__init__("billing", base_url, timeout, transport)

    def create_invoice(self, token: str, visit: dict, exited_at) -> dict:
        body = {
            "session_id": visit["id"],
            "plate": visit["plate"],
            "email": visit["email"],
            "entered_at": visit["entered_at"].isoformat(),
            "exited_at": exited_at.isoformat(),
        }
        response = self.call("POST", "/api/v1/invoices", token, json=body, idempotent=True)
        if response.is_success:
            return response.json()
        raise UpstreamError(self.name)
