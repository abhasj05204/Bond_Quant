from datetime import date
import unittest

from bondquant.domain.request import PricingRequest
from bondquant.pricing.engine import price_bond
from bondquant.risk.analytics import analytical_risk
from tests.unit.test_coupon_schedule import make_bond

try:
    import QuantLib as ql
except ImportError:
    ql = None


def qdate(day):
    return ql.Date(day.day, day.month, day.year)


@unittest.skipIf(ql is None, "Install the pinned reference-only QuantLib package")
class RiskParity(unittest.TestCase):
    def test_duration_and_convexity(self):
        for frequency, qfreq in (("annual", ql.Annual), ("semiannual", ql.Semiannual),
                                 ("quarterly", ql.Quarterly), ("monthly", ql.Monthly)):
            bond = make_bond(day_count="ACT/ACT ICMA", frequency=frequency)
            schedule = ql.Schedule(qdate(bond.issue_date), qdate(bond.maturity_date),
                                   ql.Period(qfreq), ql.NullCalendar(), ql.Unadjusted,
                                   ql.Unadjusted, ql.DateGeneration.Backward, False)
            counter = ql.ActualActual(ql.ActualActual.ISMA, schedule)
            ref = ql.FixedRateBond(0, 10000, schedule, [0.08], counter, ql.Unadjusted)
            for settlement in (date(2026, 1, 1), date(2026, 3, 15)):
                for rate in ("-0.02", "0", "0.08", "0.1"):
                    with self.subTest(frequency=frequency, settlement=settlement, rate=rate):
                        req = PricingRequest(bond, settlement, settlement, yield_rate=rate)
                        ours = analytical_risk(price_bond(req))
                        interest = ql.InterestRate(float(rate), counter, ql.Compounded, qfreq)
                        for field, mode in (("macaulay_duration", ql.Duration.Macaulay),
                                            ("modified_duration", ql.Duration.Modified)):
                            expected = ql.BondFunctions.duration(ref, interest, mode, qdate(settlement))
                            self.assertAlmostEqual(float(getattr(ours, field)), expected, delta=1e-10)
                        expected = ql.BondFunctions.convexity(ref, interest, qdate(settlement))
                        self.assertAlmostEqual(float(ours.convexity), expected, delta=1e-9)
