from bisect import bisect_left
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, DecimalException

from bondquant.conventions import year_fraction
from bondquant.domain.errors import InputError
from bondquant.domain.market import MarketSnapshot, rate_value
from bondquant.domain.validation import date_value
from bondquant.precision import working_context
from bondquant.pricing.discounting import discount_factor


@dataclass(frozen=True, slots=True)
class ZeroCurve:
    snapshot: MarketSnapshot
    extrapolation: str = "reject"
    spread: Decimal = Decimal(0)
    _times: tuple[Decimal, ...] = field(init=False, repr=False)
    _rates: tuple[Decimal, ...] = field(init=False, repr=False)

    def __post_init__(self):
        if not isinstance(self.snapshot, MarketSnapshot):
            raise InputError("snapshot", "expected MarketSnapshot")
        if self.extrapolation not in ("reject", "flat_zero"):
            raise InputError("extrapolation", "expected reject or flat_zero")
        object.__setattr__(self, "spread", rate_value(self.spread, "credit_spread"))
        times = tuple(self.time(p.maturity_date) for p in self.snapshot.points)
        if times[0] <= 0 or any(a >= b for a, b in zip(times, times[1:])):
            raise InputError("points", "curve tenors must be positive and strictly increasing")
        rates = tuple(p.zero_rate for p in self.snapshot.points)
        object.__setattr__(self, "_times", times)
        object.__setattr__(self, "_rates", rates)
        with working_context():
            for time, rate in zip(times, rates):
                discount_factor(rate + self.spread, time, self.snapshot.rate_convention)

    def time(self, day: date) -> Decimal:
        day = date_value(day, "curve.date")
        if day < self.snapshot.as_of_date:
            raise InputError("curve.date", "date precedes snapshot")
        return year_fraction(self.snapshot.as_of_date, day, self.snapshot.day_count)

    def zero_rate(self, day: date) -> Decimal:
        day = date_value(day, "curve.date")
        time = self.time(day)
        if day > self.snapshot.points[-1].maturity_date:
            if self.extrapolation == "reject":
                raise InputError("curve.date", "date exceeds curve coverage", "curve_coverage")
            return self._rates[-1]
        index = bisect_left(self._times, time)
        if index == 0:
            return self._rates[0]
        if index == len(self._times):
            raise InputError("curve.date", "day-count tenor exceeds final node", "curve_coverage")
        if self._times[index] == time:
            return self._rates[index]
        with working_context():
            left, right = self._times[index - 1:index + 1]
            a, b = self._rates[index - 1:index + 1]
            return a + (b - a) * (time - left) / (right - left)

    def discount(self, day: date) -> Decimal:
        time = self.time(day)
        with working_context():
            return discount_factor(self.zero_rate(day) + self.spread, time,
                                   self.snapshot.rate_convention)

    def settlement_discount(self, settlement: date, payment: date) -> Decimal:
        settlement = date_value(settlement, "settlement")
        payment = date_value(payment, "payment")
        if payment < settlement:
            raise InputError("payment", "payment precedes settlement")
        with working_context():
            try:
                result = self.discount(payment) / self.discount(settlement)
            except DecimalException:
                raise InputError("discount_factor", "normalized discount exceeds numerical range",
                                 "numerical_range") from None
            if result <= 0 or not result.is_finite():
                raise InputError("discount_factor", "normalized discount exceeds numerical range",
                                 "numerical_range")
            return result
