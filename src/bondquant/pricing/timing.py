from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from bondquant.cashflows.engine import CashFlow, CashFlowSchedule
from bondquant.conventions import year_fraction
from bondquant.domain.conventions import DayCount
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
                # Extremely short remaining periods can be smaller than the lag.
                if time <= 0:
                    time = year_fraction(settlement, flow.payment_date, DayCount.ACT_365F)
            result.append(TimedFlow(flow, time))
    return tuple(result)
