from decimal import Decimal, DecimalException

from bondquant.calendars import CalendarRegistry
from bondquant.domain.errors import InputError
from bondquant.domain.request import PricingRequest
from bondquant.precision import decimal_value, decimal_text, working_context
from bondquant.pricing.engine import price_bond
from bondquant.risk.analytics import analytical_risk, BP
from bondquant.risk.scenarios import shifted_request


def analyze_risk(request: PricingRequest, bump_bps: object = 1, *, axis: str = "rate",
                 calendars: CalendarRegistry | None = None) -> dict:
    bump = decimal_value(bump_bps, "bump_bps")
    if not Decimal("0.001") <= bump <= 100:
        raise InputError("bump_bps", "expected 0.001 to 100 basis points")
    baseline = price_bond(request, calendars)
    with working_context():
        try:
            down = price_bond(shifted_request(request, -bump, axis), calendars).amounts.dirty_price
            up = price_bond(shifted_request(request, bump, axis), calendars).amounts.dirty_price
            price = baseline.amounts.dirty_price
            h = bump * BP
            duration = (down - up) / (2 * price * h)
            convexity = (down + up - 2 * price) / (price * h**2)
            result = {"bond_id": request.bond.bond_id, "currency": request.bond.currency,
                      "axis": axis, "bump_bps": decimal_text(bump),
                      "baseline": baseline.amounts.as_dict(),
                      "effective_duration": decimal_text(duration),
                      "effective_convexity": decimal_text(convexity),
                      "dv01": decimal_text(price * duration * BP),
                      "up_price": decimal_text(up), "down_price": decimal_text(down)}
            # Report the actual one-bp change separately from the local derivative.
            one_bp = up if bump == 1 else price_bond(shifted_request(request, 1, axis), calendars).amounts.dirty_price
            result["pv01"] = decimal_text(price - one_bp)
            result["analytical"] = analytical_risk(baseline).as_dict() if request.market is None else None
            return result
        except DecimalException:
            raise InputError("risk", "numerical sensitivity exceeds supported range", "numerical_range") from None
