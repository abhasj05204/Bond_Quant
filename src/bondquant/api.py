"""HTTP adapter. Financial validation and calculations stay in the core."""
import os
from threading import BoundedSemaphore

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from bondquant import __version__
from bondquant.batch import price_batch
from bondquant.calendars import CalendarRegistry, HolidayCalendar
from bondquant.cashflows import generate_cashflows
from bondquant.domain.errors import InputError
from bondquant.demo_guard import DEMO_BATCH_ROWS, DEMO_WORKERS, DemoGuard, limit_demo_workload
from bondquant.domain.io import decode_json, request_summary
from bondquant.domain.market import MarketSnapshot
from bondquant.domain.request import PricingRequest
from bondquant.domain.validation import fields
from bondquant.elasticity.arc import arc_elasticity
from bondquant.elasticity.data import DemandDataset
from bondquant.elasticity.model import fit_demand
from bondquant.elasticity.scenarios import DEFAULT_CHANGES, bond_price_scenarios, price_scenarios
from bondquant.market import ZeroCurve
from bondquant.precision import decimal_text, decimal_value
from bondquant.pricing.engine import price_bond
from bondquant.pricing.yield_solver import solve_yield
from bondquant.risk.numerical import analyze_risk
from bondquant.risk.scenarios import DEFAULT_SHOCKS, scenarios

MAX_BODY = 2 * 1024 * 1024
PUBLIC_DEMO = os.getenv("BONDQUANT_PUBLIC_DEMO") == "1"
MAX_BATCH_ROWS = DEMO_BATCH_ROWS if PUBLIC_DEMO else 1000
MAX_BATCH_WORKERS = DEMO_WORKERS if PUBLIC_DEMO else 4
batch_slots = BoundedSemaphore(1)

app = FastAPI(title="BondQuant API", version=__version__,
              description="Exact-decimal fixed-income valuation. Financial numbers are returned as strings.")
origins = [origin.strip() for origin in os.getenv(
    "BONDQUANT_CORS_ORIGINS", "http://localhost:3000").split(",") if origin.strip()]
if PUBLIC_DEMO:
    app.add_middleware(DemoGuard)
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type"], allow_credentials=False)


@app.exception_handler(InputError)
async def input_error_handler(request: Request, exc: InputError):
    status = {"request_too_large": 413, "unsupported_media_type": 415,
              "invalid_json": 400, "duplicate_field": 400, "busy": 503}.get(exc.code, 422)
    return JSONResponse(status_code=status, content={"error": exc.as_dict()})


async def json_body(request: Request):
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise InputError("request", "expected application/json", "unsupported_media_type")
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > MAX_BODY:
            raise InputError("request", "body exceeds 2 MiB limit", "request_too_large")
        raw.extend(chunk)
    body = decode_json(bytes(raw))
    if PUBLIC_DEMO:
        limit_demo_workload(body)
    return body


def calendars(data):
    raw = data.get("calendars", [])
    if not isinstance(raw, list) or len(raw) > 16:
        raise InputError("calendars", "expected at most 16 calendars")
    return tuple(HolidayCalendar.from_mapping(item) for item in raw)


def valuation(body, required=(), optional=()):
    data = fields(body, {"request", *required}, {"calendars", *optional}, "body")
    return data, PricingRequest.from_mapping(data["request"]), CalendarRegistry(calendars(data))


def body_schema(required, optional=()):
    # Parsing raw bytes prevents the HTTP framework from rounding JSON decimals.
    return {"requestBody": {"required": True, "content": {"application/json": {
        "schema": {"type": "object", "required": list(required),
                   "properties": {key: {} for key in (*required, *optional)},
                   "additionalProperties": False}}}}}


@app.get("/health")
def health():
    return {"status": "ok", "version": __version__}


@app.post("/v1/validate", openapi_extra=body_schema(("request",)))
def validate(body=Depends(json_body)):
    data = fields(body, {"request"}, set(), "body")
    return request_summary(PricingRequest.from_mapping(data["request"]))


@app.post("/v1/price", openapi_extra=body_schema(("request",), ("calendars",)))
def price(body=Depends(json_body)):
    _, request, registry = valuation(body)
    return price_bond(request, registry).as_dict()


@app.post("/v1/cashflows", openapi_extra=body_schema(("request",), ("calendars",)))
def cashflows(body=Depends(json_body)):
    _, request, registry = valuation(body)
    return generate_cashflows(request.bond, registry).as_dict(request.settlement_date)


@app.post("/v1/yield", openapi_extra=body_schema(("request", "target_price"), ("calendars", "clean")))
def yield_rate(body=Depends(json_body)):
    data, request, registry = valuation(body, ("target_price",), ("clean",))
    return solve_yield(request, data["target_price"], clean=data.get("clean", True),
                       calendars=registry).as_dict()


@app.post("/v1/curve", openapi_extra=body_schema(("market",), ("dates", "spread")))
def curve(body=Depends(json_body)):
    data = fields(body, {"market"}, {"dates", "spread"}, "body")
    snapshot = MarketSnapshot.from_mapping(data["market"])
    zero = ZeroCurve(snapshot, snapshot.extrapolation, data.get("spread", "0"))
    days = data.get("dates", [p.maturity_date.isoformat() for p in snapshot.points])
    if not isinstance(days, list) or not 1 <= len(days) <= 1000:
        raise InputError("dates", "expected 1 to 1000 dates")
    return {"snapshot_id": snapshot.snapshot_id, "source": snapshot.source,
            "as_of_date": snapshot.as_of_date.isoformat(), "currency": snapshot.currency,
            "points": [{"date": day, "zero_rate": decimal_text(zero.zero_rate(day)),
                        "discount_factor": decimal_text(zero.discount(day))} for day in days]}


@app.post("/v1/risk", openapi_extra=body_schema(("request",), ("calendars", "bump_bps", "axis")))
def risk(body=Depends(json_body)):
    data, request, registry = valuation(body, optional=("bump_bps", "axis"))
    return analyze_risk(request, data.get("bump_bps", 1), axis=data.get("axis", "rate"),
                        calendars=registry)


@app.post("/v1/scenarios", openapi_extra=body_schema(("request",), ("calendars", "shocks", "axis")))
def stress(body=Depends(json_body)):
    data, request, registry = valuation(body, optional=("shocks", "axis"))
    return scenarios(request, data.get("shocks", DEFAULT_SHOCKS), axis=data.get("axis", "rate"),
                     calendars=registry)


@app.post("/v1/demand", openapi_extra=body_schema(("dataset",),
          ("request", "price", "changes", "extrapolate", "calendars")))
def demand(body=Depends(json_body)):
    data = fields(body, {"dataset"}, {"request", "price", "changes", "extrapolate", "calendars"}, "body")
    if "request" in data and "price" in data:
        raise InputError("price", "provide price or request, not both")
    dataset = DemandDataset.from_mapping(data["dataset"])
    model = fit_demand(dataset)
    changes = data.get("changes", DEFAULT_CHANGES)
    extrapolate = data.get("extrapolate", False)
    registry = CalendarRegistry(calendars(data))
    if "request" in data:
        result = bond_price_scenarios(model, price_bond(PricingRequest.from_mapping(data["request"]), registry),
                                      changes, extrapolate=extrapolate)
    else:
        base = decimal_value(data.get("price", dataset.observations[-1].price), "price")
        result = price_scenarios(model, base, changes, extrapolate=extrapolate)
    first, last = dataset.observations[0], dataset.observations[-1]
    result["endpoint_arc_elasticity"] = (decimal_text(arc_elasticity(first.price, first.quantity,
                                                                    last.price, last.quantity))
                                         if first.price != last.price else None)
    return result


@app.post("/v1/batch", openapi_extra=body_schema(("requests",), ("calendars", "workers", "include_cashflows")))
def batch(body=Depends(json_body)):
    data = fields(body, {"requests"}, {"calendars", "workers", "include_cashflows"}, "body")
    requests = data["requests"]
    workers = data.get("workers", 1)
    if not isinstance(requests, list) or not 1 <= len(requests) <= MAX_BATCH_ROWS:
        raise InputError("requests", f"HTTP batches support 1 to {MAX_BATCH_ROWS} rows; use CLI for larger portfolios")
    if type(workers) is not int or not 1 <= workers <= MAX_BATCH_WORKERS:
        raise InputError("workers", f"HTTP batches support 1 to {MAX_BATCH_WORKERS} workers")
    if not batch_slots.acquire(blocking=False):
        raise InputError("batch", "another batch is running", "busy")
    try:
        return price_batch(requests, workers=workers, calendars=calendars(data),
                           include_cashflows=data.get("include_cashflows", False))
    finally:
        batch_slots.release()
