from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from bondquant.cashflows.engine import CashFlow, CashFlowSchedule
from bondquant.conventions import year_fraction
from bondquant.domain.conventions import DayCount
from bondquant.domain.errors import InputError
from bondquant.precision import working_context


@dataclass(frozen=True, slots=True)
class TimedFlow:
    flow: CashFlow
    time: Decimal


def timed_flows(schedule: CashFlowSchedule, settlement: date) -> tuple[TimedFlow, ...]:
    """Use cumulative contractual accrual time, then adjust for payment timing."""
    remaining = schedule.remaining(settlement)
    rule = schedule.bond.day_count
    if rule != DayCount.ACT_ACT_ICMA:
        return tuple(TimedFlow(flow, year_fraction(settlement, flow.payment_date, rule))
                     for flow in remaining)
    # ICMA requires a reference period for each contractual interval.
    # Outside the contractual interval, payment lags use ACT/365F explicitly.
    result = []
    elapsed = Decimal(0)
    with working_context():
        for period, flow in zip(schedule.periods, schedule.flows):
            if settlement < period.end:
                elapsed += year_fraction(max(settlement, period.start), period.end, rule, period.reference)
            if flow.payment_date <= settlement:
                continue
            if settlement >= period.end:
                time = year_fraction(settlement, flow.payment_date, DayCount.ACT_365F)
            elif flow.payment_date >= period.end:
                time = elapsed + year_fraction(period.end, flow.payment_date, DayCount.ACT_365F)
            else:
                time = elapsed - year_fraction(flow.payment_date, period.end, DayCount.ACT_365F)
                # If payment falls inside the active accrual interval, use the
                # same reference grid for the actual partial-period horizon.
                if period.start <= settlement < flow.payment_date <= period.end:
                    time = year_fraction(settlement, flow.payment_date, rule, period.reference)
                if time <= 0:
                    raise InputError("payment_date", "adjusted ICMA payment horizon is nonpositive",
                                     "unsupported_timing")
            result.append(TimedFlow(flow, time))
    return tuple(result)
