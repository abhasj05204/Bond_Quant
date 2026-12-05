from dataclasses import dataclass
from decimal import Decimal, DecimalException

from bondquant.domain.errors import InputError
from bondquant.precision import decimal_text, working_context
from bondquant.pricing.engine import PricingResult

BP = Decimal("0.0001")


@dataclass(frozen=True, slots=True)
class AnalyticalRisk:
    macaulay_duration: Decimal
    modified_duration: Decimal
    convexity: Decimal
    dv01: Decimal

    def as_dict(self):
        return {name: decimal_text(getattr(self, name)) for name in
                ("macaulay_duration", "modified_duration", "convexity", "dv01")}


def analytical_risk(result: PricingResult) -> AnalyticalRisk:
    if not isinstance(result, PricingResult) or result.request.market is not None:
        raise InputError("pricing_mode", "analytical yield measures require flat-yield pricing")
    with working_context():
        try:
            price = result.amounts.dirty_price
            m = Decimal(result.request.yield_frequency.payments_per_year)
            base = 1 + result.request.yield_rate / m
            weights = tuple((row.present_value / price, row.time) for row in result.discounted_flows)
            macaulay = sum((weight * time for weight, time in weights), Decimal(0))
            modified = macaulay / base
            convexity = sum((weight * time * (time + 1 / m)
                             for weight, time in weights), Decimal(0)) / base**2
            return AnalyticalRisk(macaulay, modified, convexity, price * modified * BP)
        except DecimalException:
            raise InputError("risk", "analytical risk exceeds numerical range", "numerical_range") from None
