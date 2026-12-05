from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from bondquant.domain.bond import BondTerms
from bondquant.domain.conventions import Compounding, CouponFrequency
from bondquant.domain.errors import InputError
from bondquant.domain.market import MarketSnapshot, RateConvention, rate_value
from bondquant.domain.validation import date_value, enum_value, fields
from bondquant.precision import working_context


@dataclass(frozen=True, slots=True)
class PricingRequest:
    bond: BondTerms
    valuation_date: date
    settlement_date: date
    market: MarketSnapshot | None = None
    yield_rate: Decimal | None = None
    yield_frequency: CouponFrequency | None = None
    credit_spread: Decimal = Decimal(0)

    def __post_init__(self):
        if not isinstance(self.bond, BondTerms):
            raise InputError("bond", "expected BondTerms")
        for name in ("valuation_date", "settlement_date"):
            object.__setattr__(self, name, date_value(getattr(self, name), name))
        if not self.bond.issue_date <= self.valuation_date <= self.settlement_date < self.bond.maturity_date:
            raise InputError("settlement_date", "require issue <= valuation <= settlement < maturity")
        if (self.market is None) == (self.yield_rate is None):
            raise InputError("pricing_mode", "provide exactly one of market or yield_rate")
        spread = rate_value(self.credit_spread, "credit_spread")
        object.__setattr__(self, "credit_spread", spread)
        if self.market is not None:
            if not isinstance(self.market, MarketSnapshot):
                raise InputError("market", "expected MarketSnapshot")
            if self.market.currency != self.bond.currency:
                raise InputError("market.currency", "must match bond currency")
            if self.market.as_of_date > self.valuation_date:
                raise InputError("market.as_of_date", "cannot use future market data")
            if self.yield_frequency is not None:
                raise InputError("yield_frequency", "not applicable to curve pricing")
            convention = self.market.rate_convention
            if convention.compounding == Compounding.PERIODIC:
                with working_context():
                    for point in self.market.points:
                        if point.zero_rate + spread <= -convention.frequency.payments_per_year:
                            raise InputError("credit_spread", "spread makes a periodic discount base nonpositive")
        else:
            if spread != 0:
                raise InputError("credit_spread", "only applicable to curve pricing")
            frequency = self.yield_frequency
            if frequency is None:
                frequency = self.bond.frequency
                if frequency == CouponFrequency.NONE:
                    frequency = CouponFrequency.ANNUAL
            frequency = enum_value(CouponFrequency, frequency, "yield_frequency")
            convention = RateConvention(frequency=frequency)
            object.__setattr__(self, "yield_frequency", frequency)
            object.__setattr__(self, "yield_rate", convention.validate_rate(self.yield_rate, "yield_rate"))

    @classmethod
    def from_mapping(cls, data: object) -> "PricingRequest":
        values = fields(data, {"bond", "valuation_date", "settlement_date"},
                        {"market", "yield_rate", "yield_frequency", "credit_spread"}, "pricing_request")
        values["bond"] = BondTerms.from_mapping(values["bond"])
        if values.get("market") is not None:
            values["market"] = MarketSnapshot.from_mapping(values["market"])
        return cls(**values)
