from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from datetime import date

from bondquant.conventions import ReferenceSchedule, add_months
from bondquant.domain.bond import BondTerms
from bondquant.domain.conventions import BondKind, DayCount
from bondquant.domain.errors import InputError

MAX_PERIODS = 12000


@dataclass(frozen=True, slots=True)
class CouponPeriod:
    start: date
    end: date
    reference: ReferenceSchedule | None = None


def _grid(anchor: date, lower: date, upper: date, step: int, eom: bool) -> tuple[date, ...]:
    # Generate every date from the same anchor, including notional stub periods.
    left = [anchor]
    right = []
    for direction, limit, output in ((-1, lower, left), (1, upper, right)):
        if (direction == -1 and anchor <= limit) or (direction == 1 and anchor >= limit):
            continue
        for index in range(1, MAX_PERIODS + 1):
            value = add_months(anchor, direction * index * step, eom)
            output.append(value)
            if (direction == -1 and value <= limit) or (direction == 1 and value >= limit):
                break
        else:
            raise InputError("schedule", "coupon grid exceeds supported period count")
    result = tuple(reversed(left)) + tuple(right)
    if len(result) > MAX_PERIODS + 1:
        raise InputError("schedule", "coupon grid exceeds supported period count")
    return result


def generate_schedule(bond: BondTerms) -> tuple[CouponPeriod, ...]:
    if not isinstance(bond, BondTerms):
        raise InputError("bond", "expected BondTerms")
    if bond.kind == BondKind.ZERO:
        return (CouponPeriod(bond.issue_date, bond.maturity_date),)
    issue, maturity = bond.issue_date, bond.maturity_date
    first, last = bond.first_coupon_date, bond.penultimate_coupon_date
    step = 12 // bond.frequency.payments_per_year
    # Prefer the last regular date; otherwise an explicit first coupon anchors the grid.
    anchor = last or first or maturity
    grid = _grid(anchor, issue, maturity, step, bond.end_of_month)
    if first is not None and first not in grid:
        # The last explicit coupon can be a clipped February date.
        alternate = _grid(first, issue, maturity, step, bond.end_of_month)
        if last is None or last not in alternate:
            raise InputError("first_coupon_date", "explicit stub dates must share a regular coupon roll")
        grid = alternate
    interior = [day for day in grid if issue < day < maturity
                and (first is None or day >= first)
                and (last is None or day <= last)]
    boundaries = (issue, *interior, maturity)
    periods = []
    for start, end in zip(boundaries, boundaries[1:]):
        reference = None
        if bond.day_count == DayCount.ACT_ACT_ICMA:
            left = bisect_right(grid, start) - 1
            right = bisect_left(grid, end)
            reference = ReferenceSchedule(grid[left:right + 1], bond.frequency)
        periods.append(CouponPeriod(start, end, reference))
    return tuple(periods)
