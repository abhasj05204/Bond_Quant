"""Bound resource usage for the optional, single-instance public demo."""
from datetime import date
from threading import BoundedSemaphore, Lock
from time import monotonic

from bondquant.domain.errors import InputError

DEMO_BATCH_ROWS = 100
DEMO_WORKERS = 2


class DemoAdmission:
    """Global token bucket and one in-flight calculation; no forwarded-IP trust."""

    def __init__(self, burst=24, refill_per_second=1, clock=monotonic):
        self.burst = burst
        self.refill = refill_per_second
        self.clock = clock
        self.tokens = float(burst)
        self.updated = clock()
        self.lock = Lock()
        self.slot = BoundedSemaphore(1)

    def admit(self):
        with self.lock:
            now = self.clock()
            self.tokens = min(self.burst, self.tokens + (now - self.updated) * self.refill)
            self.updated = now
            if self.tokens < 1:
                return 429
            if not self.slot.acquire(blocking=False):
                return 503
            self.tokens -= 1
            return None

    def release(self):
        self.slot.release()


class DemoGuard:
    def __init__(self, app):
        self.app = app
        self.admission = DemoAdmission()

    async def __call__(self, scope, receive, send):
        if (scope["type"] != "http" or scope["method"] != "POST"
                or not scope["path"].startswith("/v1/")):
            await self.app(scope, receive, send)
            return
        status = self.admission.admit()
        if status is not None:
            from fastapi.responses import JSONResponse
            code = "rate_limited" if status == 429 else "busy"
            message = ("Demo request budget exhausted; retry shortly." if status == 429
                       else "Another demo calculation is running; retry shortly.")
            response = JSONResponse({"error": {"code": code, "field": "request", "message": message}},
                                    status_code=status, headers={"Retry-After": "2"})
            await response(scope, receive, send)
            return
        try:
            await self.app(scope, receive, send)
        finally:
            self.admission.release()


def limit_list(value, field, maximum):
    if isinstance(value, list) and len(value) > maximum:
        raise InputError(field, f"Public demo allows at most {maximum} entries", "demo_limit")


def limit_market(market):
    if isinstance(market, dict):
        limit_list(market.get("points"), "points", 100)


def limit_request(request):
    if not isinstance(request, dict):
        return
    limit_market(request.get("market"))
    bond = request.get("bond")
    if not isinstance(bond, dict):
        return
    try:
        issue = date.fromisoformat(bond.get("issue_date", ""))
        maturity = date.fromisoformat(bond.get("maturity_date", ""))
    except (ValueError, TypeError):
        return  # Domain validation retains responsibility for malformed dates.
    if (maturity - issue).days > 30 * 366:
        raise InputError("maturity_date", "Public demo supports a maximum 30-year term", "demo_limit")


def limit_demo_workload(body):
    """Reject oversized compute workloads before dispatch; core/CLI unchanged."""
    if not isinstance(body, dict):
        return
    limit_request(body.get("request"))
    limit_market(body.get("market"))
    limit_list(body.get("dates"), "dates", 100)
    limit_list(body.get("shocks"), "shocks", 21)
    limit_list(body.get("changes"), "changes", 21)
    dataset = body.get("dataset")
    if isinstance(dataset, dict):
        limit_list(dataset.get("observations"), "observations", 1000)
    calendars = body.get("calendars")
    limit_list(calendars, "calendars", 4)
    if isinstance(calendars, list):
        for calendar in calendars:
            if isinstance(calendar, dict):
                limit_list(calendar.get("holidays"), "holidays", 2000)
    requests = body.get("requests")
    limit_list(requests, "requests", DEMO_BATCH_ROWS)
    if isinstance(requests, list):
        for request in requests:
            limit_request(request)
