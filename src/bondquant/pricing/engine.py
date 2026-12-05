from dataclasses import dataclass
from decimal import Decimal, DecimalException

from bondquant.calendars import CalendarRegistry
from bondquant.cashflows import generate_cashflows
from bondquant.cashflows.engine import CashFlow
from bondquant.domain.errors import InputError
from bondquant.domain.market import RateConvention
from bondquant.domain.request import PricingRequest
from bondquant.domain.result import PriceAmounts
from bondquant.precision import decimal_text, working_context
from bondquant.pricing.discounting import discount_factor
from bondquant.pricing.timing import TimedFlow, timed_flows


@dataclass(frozen=True, slots=True)
class DiscountedFlow:
    flow: CashFlow
    time: Decimal
    factor: Decimal
    present_value: Decimal

    def as_dict(self) -> dict:
        return self.flow.as_dict() | {"discount_time": decimal_text(self.time),
                                      "discount_factor": decimal_text(self.factor),
                                      "present_value": decimal_text(self.present_value)}


@dataclass(frozen=True, slots=True)
class PricingResult:
    request: PricingRequest
    amounts: PriceAmounts
    discounted_flows: tuple[DiscountedFlow, ...]

    def as_dict(self) -> dict:
        with working_context():
            face = self.request.bond.face_value
            return {"bond_id": self.request.bond.bond_id,
                    "currency": self.request.bond.currency,
                    "settlement_date": self.request.settlement_date.isoformat(),
                    "pricing_mode": "yield", "yield_rate": decimal_text(self.request.yield_rate),
                    **self.amounts.as_dict(),
                    "clean_per_100": decimal_text(self.amounts.clean_price / face * 100),
                    "dirty_per_100": decimal_text(self.amounts.dirty_price / face * 100),
                    "cashflows": [flow.as_dict() for flow in self.discounted_flows]}


def present_value(flows: tuple[TimedFlow, ...], rate: Decimal,
                  convention: RateConvention) -> tuple[Decimal, tuple[DiscountedFlow, ...]]:
    rows = []
    with working_context():
        try:
            for item in flows:
                factor = discount_factor(rate, item.time, convention)
                value = item.flow.total * factor
                if item.flow.total > 0 and value <= 0:
                    raise InputError("price", "cash-flow present value underflowed", "numerical_range")
                rows.append(DiscountedFlow(item.flow, item.time, factor, value))
            total = sum((row.present_value for row in rows), Decimal(0))
        except DecimalException:
            raise InputError("price", "present value exceeds numerical range", "numerical_range") from None
    return total, tuple(rows)


def price_bond(request: PricingRequest, calendars: CalendarRegistry | None = None) -> PricingResult:
    if not isinstance(request, PricingRequest):
        raise InputError("request", "expected PricingRequest")
    if request.market is not None:
        raise InputError("pricing_mode", "market curve pricing is not implemented yet", "unsupported_mode")
    schedule = generate_cashflows(request.bond, calendars)
    flows = timed_flows(schedule, request.settlement_date)
    convention = RateConvention(frequency=request.yield_frequency)
    total, rows = present_value(flows, request.yield_rate, convention)
    return PricingResult(request, PriceAmounts(total, schedule.accrued_interest(request.settlement_date)), rows)
