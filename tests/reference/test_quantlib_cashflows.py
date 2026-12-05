from datetime import date
from decimal import Decimal
import unittest

from bondquant.cashflows import generate_cashflows
from tests.unit.test_coupon_schedule import make_bond

try:
    import QuantLib as ql
except ImportError:
    ql = None


def qdate(day):
    return ql.Date(day.day, day.month, day.year)


@unittest.skipIf(ql is None, "Install the pinned reference-only QuantLib package")
class CashFlowParity(unittest.TestCase):
    def compare_bond(self, bond, first=None, last=None):
        calendar = ql.WeekendsOnly()
        rules = {"unadjusted": ql.Unadjusted, "following": ql.Following,
                 "modified_following": ql.ModifiedFollowing, "preceding": ql.Preceding,
                 "modified_preceding": ql.ModifiedPreceding}
        frequency = {"annual": ql.Annual, "semiannual": ql.Semiannual,
                     "quarterly": ql.Quarterly, "monthly": ql.Monthly}
        schedule = ql.Schedule(qdate(bond.issue_date), qdate(bond.maturity_date),
                               ql.Period(frequency[bond.frequency.value]), calendar,
                               ql.Unadjusted, ql.Unadjusted, ql.DateGeneration.Backward,
                               bond.end_of_month, qdate(first) if first else ql.Date(),
                               qdate(last) if last else ql.Date())
        day_count = {"ACT/360": ql.Actual360(), "ACT/365F": ql.Actual365Fixed(),
                     "ACT/ACT ISDA": ql.ActualActual(ql.ActualActual.ISDA),
                     "30/360 US": ql.Thirty360(ql.Thirty360.USA),
                     "30E/360": ql.Thirty360(ql.Thirty360.European),
                     "ACT/ACT ICMA": ql.ActualActual(ql.ActualActual.ISMA, schedule)}
        ref = ql.FixedRateBond(0, float(bond.face_value), schedule,
                               [float(bond.coupon_rate)], day_count[bond.day_count.value],
                               rules[bond.business_day.value], float(bond.redemption_factor * 100),
                               qdate(bond.issue_date), calendar)
        ours = generate_cashflows(bond)
        self.assertEqual(len(ref.cashflows()), len(ours.flows) + 1)
        for actual, expected in zip(ours.flows, ref.cashflows()[:-1]):
            self.assertEqual(qdate(actual.payment_date), expected.date())
            self.assertAlmostEqual(float(actual.coupon), expected.amount(), delta=1e-8)
        self.assertEqual(qdate(ours.flows[-1].payment_date), ref.cashflows()[-1].date())
        self.assertAlmostEqual(float(ours.flows[-1].principal), ref.cashflows()[-1].amount(), delta=1e-8)
        for settlement in (date(2026, 4, 1), date(2027, 2, 1)):
            if bond.issue_date <= settlement < bond.maturity_date:
                expected = ref.accruedAmount(qdate(settlement)) * float(bond.face_value) / 100
                self.assertAlmostEqual(float(ours.accrued_interest(settlement)), expected, delta=1e-8)

    def test_regular_bonds(self):
        for convention in ("ACT/360", "ACT/365F", "ACT/ACT ISDA", "30/360 US", "30E/360", "ACT/ACT ICMA"):
            for frequency in ("annual", "semiannual", "quarterly", "monthly"):
                with self.subTest(convention=convention, frequency=frequency):
                    self.compare_bond(make_bond(day_count=convention, frequency=frequency,
                                               redemption_factor="1.02"))

    def test_holiday_adjusted_payments(self):
        self.compare_bond(make_bond(issue_date="2026-01-31", maturity_date="2031-01-31",
                                    day_count="30E/360", business_day="following", end_of_month=True))

    def test_short_first_stub(self):
        self.compare_bond(make_bond(issue_date="2026-03-15", day_count="ACT/ACT ICMA"))

    def test_long_first_stub(self):
        first = date(2027, 1, 1)
        self.compare_bond(make_bond(issue_date="2026-03-15", first_coupon_date=first,
                                    day_count="ACT/ACT ICMA"), first=first)

    def test_zero_coupon_redemption(self):
        bond = make_bond(kind="zero_coupon", coupon_rate="0", frequency="none", redemption_factor="1.03")
        reference = ql.ZeroCouponBond(0, ql.WeekendsOnly(), 10000, qdate(bond.maturity_date),
                                      ql.Unadjusted, 103, qdate(bond.issue_date))
        ours = generate_cashflows(bond)
        self.assertEqual(qdate(ours.flows[0].payment_date), reference.cashflows()[0].date())
        self.assertAlmostEqual(float(ours.flows[0].principal), reference.cashflows()[0].amount(), delta=1e-8)
        self.assertEqual(ours.accrued_interest("2027-01-01"), Decimal(0))

    def test_short_last_stub(self):
        last = date(2030, 7, 1)
        self.compare_bond(make_bond(maturity_date="2030-10-15", penultimate_coupon_date=last,
                                    day_count="ACT/ACT ICMA"), last=last)

    def test_long_last_stub(self):
        last = date(2030, 7, 1)
        self.compare_bond(make_bond(maturity_date="2031-04-01", penultimate_coupon_date=last,
                                    day_count="ACT/ACT ICMA"), last=last)
