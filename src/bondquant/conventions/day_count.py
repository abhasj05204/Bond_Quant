from bisect import bisect_right
from calendar import isleap
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from fractions import Fraction

from bondquant.conventions.dates import is_month_end
from bondquant.domain.conventions import CouponFrequency, DayCount
from bondquant.domain.errors import InputError
from bondquant.domain.validation import date_value, enum_value
from bondquant.precision import working_context


@dataclass(frozen=True, slots=True)
class ReferenceSchedule:
    """Unadjusted boundaries of regular or notional coupon periods."""
    boundaries: tuple[date, ...]
    frequency: CouponFrequency

    def __post_init__(self):
        if not isinstance(self.boundaries, (tuple, list)) or not 2 <= len(self.boundaries) <= 12001:
            raise InputError("reference.boundaries", "expected 2 to 12001 dates")
        dates = tuple(date_value(d, "reference.boundaries") for d in self.boundaries)
        if any(a >= b for a, b in zip(dates, dates[1:])):
            raise InputError("reference.boundaries", "dates must be strictly increasing")
        freq = enum_value(CouponFrequency, self.frequency, "reference.frequency")
        if freq == CouponFrequency.NONE:
            raise InputError("reference.frequency", "coupon frequency required")
        months = 12 // freq.payments_per_year
        for left, right in zip(dates, dates[1:]):
            if (right.year - left.year) * 12 + right.month - left.month != months:
                raise InputError("reference.boundaries", "notional periods must match coupon frequency")
        # A clipped month-end can represent any nominal day up to 31.
        # Intersect the possible roll days across the entire reference grid.
        low, high = 1, 31
        for day in dates:
            low = max(low, day.day)
            if not is_month_end(day):
                high = min(high, day.day)
        if low > high:
            raise InputError("reference.boundaries", "notional periods must share a consistent roll day")
        object.__setattr__(self, "boundaries", dates)
        object.__setattr__(self, "frequency", freq)

    def fraction(self, start: date, end: date) -> Fraction:
        start, end = date_value(start, "start"), date_value(end, "end")
        dates = self.boundaries
        if not dates[0] <= start <= end <= dates[-1]:
            raise InputError("reference.boundaries", "reference periods must cover the entire accrual interval")
        if start == end:
            return Fraction(0)
        index = bisect_right(dates, start) - 1
        total = Fraction(0)
        for i in range(index, len(dates) - 1):
            left, right = dates[i:i + 2]
            overlap = (min(end, right) - max(start, left)).days
            if overlap > 0:
                total += Fraction(overlap, (right - left).days * self.frequency.payments_per_year)
            if right >= end:
                break
        return total


def _isda(start: date, end: date) -> Fraction:
    if start.year == end.year:
        return Fraction((end - start).days, 366 if isleap(start.year) else 365)
    first = Fraction((date(start.year + 1, 1, 1) - start).days,
                     366 if isleap(start.year) else 365)
    last = Fraction((end - date(end.year, 1, 1)).days,
                    366 if isleap(end.year) else 365)
    return first + (end.year - start.year - 1) + last


def _thirty_days(start: date, end: date, european: bool) -> int:
    first, last = start.day, end.day
    if european:
        first, last = min(first, 30), min(last, 30)
    else:
        start_feb = start.month == 2 and is_month_end(start)
        end_feb = end.month == 2 and is_month_end(end)
        if start_feb:
            first = 30
            if end_feb:
                last = 30
        first = min(first, 30)
        if first == 30 and last == 31:
            last = 30
    return 360 * (end.year - start.year) + 30 * (end.month - start.month) + last - first


def year_fraction(start: date, end: date, convention: DayCount,
                  reference: ReferenceSchedule | None = None) -> Decimal:
    """Accrual over [start, end); reverse intervals are explicitly unsupported."""
    start, end = date_value(start, "start"), date_value(end, "end")
    convention = enum_value(DayCount, convention, "day_count")
    if start > end:
        raise InputError("end", "must not precede start")
    if convention == DayCount.ACT_ACT_ICMA:
        if not isinstance(reference, ReferenceSchedule):
            raise InputError("reference", "ACT/ACT ICMA requires explicit coupon reference periods")
        fraction = reference.fraction(start, end)
    elif reference is not None:
        raise InputError("reference", "reference periods only apply to ACT/ACT ICMA")
    elif start == end:
        fraction = Fraction(0)
    elif convention == DayCount.ACT_360:
        fraction = Fraction((end - start).days, 360)
    elif convention == DayCount.ACT_365F:
        fraction = Fraction((end - start).days, 365)
    elif convention == DayCount.ACT_ACT_ISDA:
        fraction = _isda(start, end)
    else:
        fraction = Fraction(_thirty_days(start, end, convention == DayCount.THIRTY_E_360), 360)
    with working_context():
        return Decimal(fraction.numerator) / Decimal(fraction.denominator)
