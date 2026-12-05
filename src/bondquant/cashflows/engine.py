from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from bondquant.calendars import CalendarRegistry, adjust
from bondquant.conventions import year_fraction
from bondquant.domain.bond import BondTerms
from bondquant.domain.conventions import BondKind
from bondquant.domain.errors import InputError
from bondquant.domain.validation import date_value
from bondquant.precision import decimal_text, working_context
from bondquant.schedules import CouponPeriod, generate_schedule


@dataclass(frozen=True, slots=True)
class CashFlow:
    accrual_start: date
    accrual_end: date
    payment_date: date
    year_fraction: Decimal
    coupon: Decimal
    principal: Decimal

    @property
    def total(self) -> Decimal:
        with working_context():
            return self.coupon + self.principal

    def as_dict(self) -> dict:
        return {"accrual_start": self.accrual_start.isoformat(),
                "accrual_end": self.accrual_end.isoformat(),
                "payment_date": self.payment_date.isoformat(),
                "year_fraction": decimal_text(self.year_fraction),
                "coupon": decimal_text(self.coupon),
                "principal": decimal_text(self.principal),
                "total": decimal_text(self.total)}


@dataclass(frozen=True, slots=True)
class CashFlowSchedule:
    bond: BondTerms
    periods: tuple[CouponPeriod, ...]
    flows: tuple[CashFlow, ...]

    def remaining(self, settlement: date) -> tuple[CashFlow, ...]:
        settlement = self._settlement(settlement)
        return tuple(flow for flow in self.flows if flow.payment_date > settlement)

    def _settlement(self, settlement: date) -> date:
        settlement = date_value(settlement, "settlement_date")
        if not self.bond.issue_date <= settlement < self.bond.maturity_date:
            raise InputError("settlement_date", "require issue <= settlement < maturity")
        if settlement >= self.flows[-1].payment_date:
            raise InputError("settlement_date", "redemption has already been paid")
        return settlement

    def accrued_interest(self, settlement: date) -> Decimal:
        settlement = self._settlement(settlement)
        if self.bond.kind == BondKind.ZERO:
            return Decimal(0)
        # Accrue each unpaid coupon up to settlement, including delayed payments.
        # A payment on settlement belongs to the seller under our convention.
        with working_context():
            accrued = Decimal(0)
            for period, flow in zip(self.periods, self.flows):
                if flow.payment_date <= settlement or settlement <= period.start:
                    continue
                if settlement >= period.end:
                    accrued += flow.coupon
                else:
                    fraction = year_fraction(period.start, settlement, self.bond.day_count, period.reference)
                    accrued += self.bond.face_value * self.bond.coupon_rate * fraction
            return accrued

    def as_dict(self, settlement: date) -> dict:
        settlement = self._settlement(settlement)
        remaining = self.remaining(settlement)
        with working_context():
            total_coupon = sum((flow.coupon for flow in remaining), Decimal(0))
            total_principal = sum((flow.principal for flow in remaining), Decimal(0))
            return {"bond_id": self.bond.bond_id, "currency": self.bond.currency,
                    "settlement_date": settlement.isoformat(),
                    "accrued_interest": decimal_text(self.accrued_interest(settlement)),
                    "remaining_coupon": decimal_text(total_coupon),
                    "remaining_principal": decimal_text(total_principal),
                    "remaining_total": decimal_text(total_coupon + total_principal),
                    "cashflows": [flow.as_dict() for flow in remaining]}


def generate_cashflows(bond: BondTerms, calendars: CalendarRegistry | None = None) -> CashFlowSchedule:
    periods = generate_schedule(bond)
    registry = calendars if calendars is not None else CalendarRegistry()
    if not isinstance(registry, CalendarRegistry):
        raise InputError("calendars", "expected CalendarRegistry")
    calendar = registry.resolve(bond.calendar_id)
    flows = []
    with working_context():
        for period in periods:
            payment = adjust(period.end, bond.business_day, calendar)
            if payment <= period.start:
                raise InputError("payment_date", "adjusted payment must follow accrual start")
            if flows and payment < flows[-1].payment_date:
                raise InputError("payment_date", "adjustments reverse payment order")
            fraction = year_fraction(period.start, period.end, bond.day_count, period.reference)
            coupon = bond.face_value * bond.coupon_rate * fraction
            principal = bond.face_value * bond.redemption_factor if period.end == bond.maturity_date else Decimal(0)
            flows.append(CashFlow(period.start, period.end, payment, fraction, coupon, principal))
    return CashFlowSchedule(bond, periods, tuple(flows))
