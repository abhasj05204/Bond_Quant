from datetime import date
from decimal import Decimal, localcontext
import unittest

from bondquant.calendars import CalendarRegistry, HolidayCalendar
from bondquant.cashflows import generate_cashflows
from bondquant.domain.errors import InputError
from bondquant.precision import working_context
from tests.unit.test_coupon_schedule import make_bond


class CashFlowTests(unittest.TestCase):
    def test_regular_coupon_and_redemption(self):
        bond = make_bond(day_count="30E/360", redemption_factor="1.02")
        schedule = generate_cashflows(bond)
        self.assertEqual(len(schedule.flows), 10)
        self.assertTrue(all(flow.coupon == Decimal(400) for flow in schedule.flows))
        self.assertTrue(all(flow.principal == 0 for flow in schedule.flows[:-1]))
        self.assertEqual(schedule.flows[-1].principal, Decimal(10200))
        self.assertEqual(schedule.flows[-1].total, Decimal(10600))

    def test_actual_day_coupon(self):
        schedule = generate_cashflows(make_bond(day_count="ACT/365F"))
        with working_context():
            expected = Decimal(10000) * Decimal("0.08") * (Decimal(181) / Decimal(365))
        self.assertEqual(schedule.flows[0].coupon, expected)

    def test_zero_coupon(self):
        schedule = generate_cashflows(make_bond(kind="zero_coupon", coupon_rate="0", frequency="none"))
        self.assertEqual(len(schedule.flows), 1)
        self.assertEqual(schedule.flows[0].total, Decimal(10000))
        self.assertEqual(schedule.accrued_interest("2027-01-01"), 0)

    def test_accrual_and_settlement_exclusion(self):
        schedule = generate_cashflows(make_bond(day_count="30E/360"))
        self.assertEqual(schedule.accrued_interest("2026-01-01"), 0)
        self.assertEqual(schedule.accrued_interest("2026-04-01"), Decimal(200))
        self.assertEqual(schedule.accrued_interest("2026-07-01"), 0)
        self.assertEqual(len(schedule.remaining("2026-07-01")), 9)
        self.assertEqual(len(schedule.remaining("2026-06-30")), 10)

    def test_delayed_coupon_accrual(self):
        bond = make_bond(issue_date="2024-02-29", maturity_date="2025-02-28",
                         day_count="30E/360", business_day="following", end_of_month=True)
        schedule = generate_cashflows(bond)
        self.assertEqual(schedule.flows[0].accrual_end, date(2024, 8, 31))
        self.assertEqual(schedule.flows[0].payment_date, date(2024, 9, 2))
        with working_context():
            self.assertEqual(schedule.accrued_interest("2024-09-01"),
                             schedule.flows[0].coupon + Decimal(800) / Decimal(360))

    def test_preceding_payment_excludes_paid_coupon(self):
        schedule = generate_cashflows(make_bond(issue_date="2024-02-29", maturity_date="2025-02-28",
                                                  day_count="30E/360", business_day="preceding", end_of_month=True))
        self.assertEqual(schedule.flows[0].payment_date, date(2024, 8, 30))
        self.assertEqual(schedule.accrued_interest("2024-08-30"), 0)
        self.assertEqual(len(schedule.remaining("2024-08-30")), 1)

    def test_custom_holiday(self):
        calendar = HolidayCalendar("CUSTOM", holidays={"2026-07-01"})
        bond = make_bond(calendar_id="CUSTOM", business_day="following")
        schedule = generate_cashflows(bond, CalendarRegistry([calendar]))
        self.assertEqual(schedule.flows[0].payment_date, date(2026, 7, 2))
        with self.assertRaises(InputError):
            generate_cashflows(bond)

    def test_icma_long_stub_coupon(self):
        bond = make_bond(issue_date="2026-03-15", first_coupon_date="2027-01-01", day_count="ACT/ACT ICMA")
        schedule = generate_cashflows(bond)
        with working_context():
            expected = Decimal(800) * (Decimal(108) / Decimal(362) + Decimal("0.5"))
        self.assertLessEqual(abs(schedule.flows[0].coupon - expected), Decimal("1e-24"))

    def test_invalid_settlement(self):
        schedule = generate_cashflows(make_bond())
        for settlement in ("2025-12-31", "2031-01-01"):
            with self.assertRaises(InputError):
                schedule.remaining(settlement)

    def test_context_isolation(self):
        bond = make_bond()
        expected = generate_cashflows(bond).as_dict("2026-03-03")
        with localcontext() as ctx:
            ctx.prec = 3
            self.assertEqual(generate_cashflows(bond).as_dict("2026-03-03"), expected)
