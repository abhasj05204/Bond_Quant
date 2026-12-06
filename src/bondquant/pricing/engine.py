from dataclasses import dataclass
from datetime import date
from decimal import Decimal, DecimalException

from bondquant.calendars import CalendarRegistry
from bondquant.cashflows import generate_cashflows
from bondquant.cashflows.engine import CashFlow
from bondquant.domain.errors import InputError
from bondquant.domain.market import RateConvention
from bondquant.domain.request import PricingRequest
from bondquant.domain.result import PriceAmounts
from bondquant.precision import decimal_text, working_context
from bondquant.market import ZeroCurve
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

    def as_dict(self, *, include_cashflows: bool = True) -> dict:
        with working_context():
            face = self.request.bond.face_value
            market = self.request.market
            mode = ({"pricing_mode": "yield", "yield_rate": decimal_text(self.request.yield_rate)}
                    if market is None else {"pricing_mode": "curve", "market_snapshot_id": market.snapshot_id,
                                            "market_source": market.source, "market_as_of_date": market.as_of_date.isoformat(),
                                            "credit_spread": decimal_text(self.request.credit_spread),
                                            "extrapolation": market.extrapolation})
            result = {"bond_id": self.request.bond.bond_id,
                    "currency": self.request.bond.currency,
                    "settlement_date": self.request.settlement_date.isoformat(),
                    **mode,
                    **self.amounts.as_dict(),
                    "clean_per_100": decimal_text(self.amounts.clean_price / face * 100),
                    "dirty_per_100": decimal_text(self.amounts.dirty_price / face * 100)}
            if include_cashflows:
                result["cashflows"] = [flow.as_dict() for flow in self.discounted_flows]
            return result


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
    schedule = generate_cashflows(request.bond, calendars)
    if request.market is None:
        flows = timed_flows(schedule, request.settlement_date)
        convention = RateConvention(frequency=request.yield_frequency)
        total, rows = present_value(flows, request.yield_rate, convention)
    else:
        curve = ZeroCurve(request.market, request.market.extrapolation, request.credit_spread)
        total, rows = curve_present_value(schedule.remaining(request.settlement_date), curve,
                                          request.settlement_date)
    return PricingResult(request, PriceAmounts(total, schedule.accrued_interest(request.settlement_date)), rows)

def curve_present_value(flows: tuple[CashFlow, ...], curve: ZeroCurve,
                        settlement: date) -> tuple[Decimal, tuple[DiscountedFlow, ...]]:
    rows = []
    with working_context():
        try:
            denominator = curve.discount(settlement)
            settlement_time = curve.time(settlement)
            for flow in flows:
                factor = curve.discount(flow.payment_date) / denominator
                value = flow.total * factor
                if factor <= 0 or (flow.total > 0 and value <= 0):
                    raise InputError("price", "normalized present value underflowed", "numerical_range")
                time = curve.time(flow.payment_date) - settlement_time
                rows.append(DiscountedFlow(flow, time, factor, value))
            total = sum((row.present_value for row in rows), Decimal(0))
        except DecimalException:
            raise InputError("price", "curve present value exceeds numerical range", "numerical_range") from None
    return total, tuple(rows)
