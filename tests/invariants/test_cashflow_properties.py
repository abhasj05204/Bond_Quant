from datetime import date, timedelta
from decimal import Decimal
from random import Random
import unittest

from bondquant.cashflows import generate_cashflows
from bondquant.precision import working_context
from tests.unit.test_coupon_schedule import make_bond


class CashFlowInvariants(unittest.TestCase):
    def test_seeded_portfolios(self):
        rng = Random(2026)
        for _ in range(150):
            issue = date(2020, 1, 1) + timedelta(days=rng.randrange(1000))
            maturity = issue + timedelta(days=rng.randrange(30, 2500))
            bond = make_bond(issue_date=issue, maturity_date=maturity,
                             face_value=str(rng.randrange(1, 10000000)),
                             coupon_rate=str(Decimal(rng.randrange(1, 20)) / 100),
                             frequency=rng.choice(["annual", "semiannual", "quarterly", "monthly"]),
                             day_count=rng.choice(["ACT/360", "ACT/365F", "ACT/ACT ISDA", "30E/360", "ACT/ACT ICMA"]),
                             end_of_month=rng.choice([True, False]))
            schedule = generate_cashflows(bond)
            with working_context():
                self.assertEqual(sum(f.principal for f in schedule.flows), bond.face_value)
                self.assertTrue(all(f.coupon >= 0 for f in schedule.flows))
                self.assertEqual(schedule.flows[-1].accrual_end, maturity)
                self.assertTrue(all(a.accrual_end == b.accrual_start for a, b in zip(schedule.flows, schedule.flows[1:])))
                settlement = issue + timedelta(days=rng.randrange((maturity - issue).days))
                self.assertEqual(schedule.as_dict(settlement), generate_cashflows(bond).as_dict(settlement))
                self.assertTrue(all(f.payment_date > settlement for f in schedule.remaining(settlement)))
                self.assertGreaterEqual(schedule.accrued_interest(settlement), 0)
