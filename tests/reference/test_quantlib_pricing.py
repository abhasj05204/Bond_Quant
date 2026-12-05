from datetime import date
from decimal import Decimal
import unittest

from bondquant.domain.request import PricingRequest
from bondquant.pricing.engine import price_bond
from bondquant.pricing.yield_solver import solve_yield
from tests.unit.test_coupon_schedule import make_bond

try:
    import QuantLib as ql
except ImportError:
    ql = None


def qdate(day):
    return ql.Date(day.day, day.month, day.year)


@unittest.skipIf(ql is None, "Install the pinned reference-only QuantLib package")
class PricingParity(unittest.TestCase):
    def test_regular_coupon_bonds(self):
        # On coupon dates, regular ICMA periods agree with standard street yield.
        for frequency, qfreq in (("annual", ql.Annual), ("semiannual", ql.Semiannual),
                                 ("quarterly", ql.Quarterly), ("monthly", ql.Monthly)):
            bond = make_bond(day_count="ACT/ACT ICMA", frequency=frequency)
            schedule = ql.Schedule(qdate(bond.issue_date), qdate(bond.maturity_date),
                                   ql.Period(qfreq), ql.NullCalendar(), ql.Unadjusted,
                                   ql.Unadjusted, ql.DateGeneration.Backward, False)
            counter = ql.ActualActual(ql.ActualActual.ISMA, schedule)
            ref = ql.FixedRateBond(0, 10000, schedule, [0.08], counter, ql.Unadjusted)
            for settlement in (date(2026, 1, 1), date(2026, 3, 15), date(2028, 1, 1)):
                for rate in ("-0.02", "0", "0.08", "0.10"):
                    with self.subTest(frequency=frequency, settlement=settlement, rate=rate):
                        req = PricingRequest(bond, settlement, settlement, yield_rate=rate)
                        ours = price_bond(req).amounts
                        expected = ref.dirtyPrice(float(rate), counter, ql.Compounded, qfreq,
                                                  qdate(settlement)) * 100
                        self.assertAlmostEqual(float(ours.dirty_price), expected, delta=1e-8)
                        clean = ref.cleanPrice(float(rate), counter, ql.Compounded, qfreq,
                                               qdate(settlement)) * 100
                        self.assertAlmostEqual(float(ours.clean_price), clean, delta=1e-8)
                        self.assertAlmostEqual(float(solve_yield(req, ours.clean_price).yield_rate),
                                               float(rate), delta=1e-12)

    def test_zero_coupon(self):
        bond = make_bond(kind="zero_coupon", coupon_rate="0", frequency="none", day_count="ACT/365F")
        settlement = date(2026, 3, 3)
        counter = ql.Actual365Fixed()
        ref = ql.ZeroCouponBond(0, ql.NullCalendar(), 10000, qdate(bond.maturity_date),
                               ql.Unadjusted, 100, qdate(bond.issue_date))
        for rate in ("-0.02", "0", "0.10"):
            req = PricingRequest(bond, settlement, settlement, yield_rate=rate)
            expected = ref.dirtyPrice(float(rate), counter, ql.Compounded, ql.Annual, qdate(settlement)) * 100
            self.assertAlmostEqual(float(price_bond(req).amounts.dirty_price), expected, delta=1e-8)
