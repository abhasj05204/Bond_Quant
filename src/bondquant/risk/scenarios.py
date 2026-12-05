from dataclasses import replace
from decimal import Decimal, DecimalException

from bondquant.calendars import CalendarRegistry
from bondquant.domain.errors import InputError
from bondquant.domain.request import PricingRequest
from bondquant.precision import decimal_value, decimal_text, working_context
from bondquant.pricing.engine import price_bond

DEFAULT_SHOCKS = (-100, -50, -25, 0, 25, 50, 100)


def shifted_request(request: PricingRequest, shock_bps: object,
                    axis: str = "rate") -> PricingRequest:
    if not isinstance(request, PricingRequest):
        raise InputError("request", "expected PricingRequest")
    if axis not in ("rate", "spread"):
        raise InputError("axis", "expected rate or spread")
    shock = decimal_value(shock_bps, "shock_bps")
    if abs(shock) > 10000:
        raise InputError("shock_bps", "absolute shock must not exceed 10000 basis points")
    with working_context():
        shift = shock / 10000
        if request.market is None:
            if axis == "spread":
                raise InputError("axis", "spread shocks require curve pricing")
            return replace(request, yield_rate=request.yield_rate + shift)
        if axis == "spread":
            return replace(request, credit_spread=request.credit_spread + shift)
        points = tuple(replace(p, zero_rate=p.zero_rate + shift) for p in request.market.points)
        return replace(request, market=replace(request.market, points=points))


def scenarios(request: PricingRequest, shocks=DEFAULT_SHOCKS, *, axis="rate",
              calendars: CalendarRegistry | None = None) -> dict:
    if not isinstance(shocks, (tuple, list)) or not 1 <= len(shocks) <= 201:
        raise InputError("shocks", "expected 1 to 201 shocks")
    if not isinstance(request, PricingRequest):
        raise InputError("request", "expected PricingRequest")
    if axis not in ("rate", "spread") or (axis == "spread" and request.market is None):
        raise InputError("axis", "unsupported shock axis for pricing mode")
    baseline = price_bond(request, calendars).amounts
    rows = []
    with working_context():
        for shock in shocks:
            value = decimal_value(shock, "shock_bps")
            try:
                price = price_bond(shifted_request(request, value, axis), calendars).amounts
                change = price.dirty_price - baseline.dirty_price
                rows.append({"shock_bps": decimal_text(value), **price.as_dict(),
                             "price_change": decimal_text(change),
                             "change_pct": decimal_text(change / baseline.dirty_price * 100)})
            except InputError as exc:
                rows.append({"shock_bps": decimal_text(value), "error": exc.as_dict()})
            except DecimalException:
                rows.append({"shock_bps": decimal_text(value), "error":
                             InputError("risk", "scenario exceeds numerical range", "numerical_range").as_dict()})
    return {"axis": axis, "baseline": baseline.as_dict(), "scenarios": rows}
