from dataclasses import dataclass
import re
from decimal import Decimal, DecimalException

from bondquant.calendars import CalendarRegistry
from bondquant.cashflows import generate_cashflows
from bondquant.domain.errors import InputError
from bondquant.domain.market import RateConvention
from bondquant.domain.request import PricingRequest
from bondquant.precision import decimal_value, decimal_text, working_context, working_decimal
from bondquant.pricing.timing import timed_flows

MAX_ITERATIONS = 160
RATE_TOLERANCE = Decimal("1e-27")
RELATIVE_PRICE_TOLERANCE = Decimal("1e-25")


@dataclass(frozen=True, slots=True)
class YieldSolution:
    yield_rate: Decimal
    iterations: int
    residual: Decimal

    def as_dict(self):
        return {"yield_rate": decimal_text(self.yield_rate), "iterations": self.iterations,
                "price_residual": decimal_text(self.residual)}


def solve_yield(request: PricingRequest, target_price: object, *, clean: bool = True,
                calendars: CalendarRegistry | None = None) -> YieldSolution:
    if not isinstance(request, PricingRequest) or request.market is not None:
        raise InputError("request", "yield solving requires a flat-yield pricing request")
    if type(clean) is not bool:
        raise InputError("clean", "expected boolean")
    # Engine-produced monetary amounts can exceed the input term-sheet range.
    if isinstance(target_price, Decimal):
        target = working_decimal(target_price, "target_price")
    elif isinstance(target_price, str) and len(target_price) <= 1100:
        if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", target_price):
            raise InputError("target_price", "invalid decimal representation")
        try:
            target = working_decimal(Decimal(target_price), "target_price")
        except DecimalException:
            raise InputError("target_price", "invalid decimal representation") from None
    else:
        target = decimal_value(target_price, "target_price")
    schedule = generate_cashflows(request.bond, calendars)
    flows = timed_flows(schedule, request.settlement_date)
    if not any(item.time > 0 and item.flow.total > 0 for item in flows):
        raise InputError("yield", "price is independent of yield", "unidentifiable_yield")
    with working_context():
        if clean:
            target += schedule.accrued_interest(request.settlement_date)
        if target <= 0:
            raise InputError("target_price", "target dirty price must be positive")
        m = Decimal(request.yield_frequency.payments_per_year)
        amounts = tuple((item.flow.total, m * item.time) for item in flows if item.flow.total > 0)

        def evaluate(rate):
            # Overflow on the lower side is a valid positive bracket sign.
            try:
                base = 1 + rate / m
                return sum((amount * base ** (-exponent) for amount, exponent in amounts), Decimal(0))
            except DecimalException:
                if rate < 0:
                    return Decimal("Infinity")
                raise InputError("yield", "solver exceeded numerical range", "numerical_range") from None

        lower = max(Decimal(-10), -m + Decimal("1e-30"))
        upper = Decimal(10)
        low_price, high_price = evaluate(lower), evaluate(upper)
        tolerance = target * RELATIVE_PRICE_TOLERANCE
        for endpoint, value in ((lower, low_price), (upper, high_price)):
            if value.is_finite() and abs(value - target) <= tolerance:
                return YieldSolution(endpoint, 0, value - target)
        if target > low_price or target < high_price:
            raise InputError("target_price", "price is outside the supported yield bracket", "unbracketed_yield")
        for iteration in range(1, MAX_ITERATIONS + 1):
            mid = (lower + upper) / 2
            value = evaluate(mid)
            if value.is_finite():
                residual = value - target
                if abs(residual) <= tolerance and upper - lower <= RATE_TOLERANCE:
                    return YieldSolution(mid, iteration, residual)
                if residual == 0:
                    return YieldSolution(mid, iteration, residual)
            if value > target:
                lower = mid
            else:
                upper = mid
        raise InputError("yield", "solver did not converge within iteration limit", "nonconvergence")
