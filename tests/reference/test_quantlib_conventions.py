from datetime import date, timedelta
from random import Random
import unittest

from bondquant.conventions import ReferenceSchedule, year_fraction
from bondquant.calendars import CalendarRegistry, adjust
from bondquant.domain.conventions import BusinessDay, DayCount

try:
    import QuantLib as ql
except ImportError:
    ql = None


def qdate(day):
    return ql.Date(day.day, day.month, day.year)


@unittest.skipIf(ql is None, "Install the pinned reference-only QuantLib package")
class QuantLibParity(unittest.TestCase):
    def test_day_counts(self):
        random = Random(2026)
        anchor = date(1990, 1, 1)
        counters = {
            DayCount.ACT_360: ql.Actual360(),
            DayCount.ACT_365F: ql.Actual365Fixed(),
            DayCount.ACT_ACT_ISDA: ql.ActualActual(ql.ActualActual.ISDA),
            DayCount.THIRTY_360_US: ql.Thirty360(ql.Thirty360.USA),
            DayCount.THIRTY_E_360: ql.Thirty360(ql.Thirty360.European),
        }
        pairs = [(date(2024, 2, 29), date(2024, 3, 31)),
                 (date(2023, 2, 28), date(2024, 2, 29))]
        for _ in range(500):
            a = anchor + timedelta(days=random.randrange(12000))
            pairs.append((a, a + timedelta(days=random.randrange(2000))))
        for a, b in pairs:
            for rule, counter in counters.items():
                with self.subTest(a=a, b=b, rule=rule):
                    self.assertAlmostEqual(float(year_fraction(a, b, rule)),
                                           counter.yearFraction(qdate(a), qdate(b)), delta=2e-14)

    def test_icma_reference_period(self):
        a, b = date(2024, 1, 31), date(2024, 7, 31)
        reference = ReferenceSchedule((a, b), "semiannual")
        counter = ql.ActualActual(ql.ActualActual.ISMA)
        for offset in range((b - a).days):
            start = a + timedelta(days=offset)
            self.assertAlmostEqual(float(year_fraction(start, b, DayCount.ACT_ACT_ICMA, reference)),
                                   counter.yearFraction(qdate(start), qdate(b), qdate(a), qdate(b)), delta=2e-14)

    def test_business_day_adjustments(self):
        qcalendar = ql.WeekendsOnly()
        calendar = CalendarRegistry().resolve("WEEKENDS")
        rules = {BusinessDay.UNADJUSTED: ql.Unadjusted, BusinessDay.FOLLOWING: ql.Following,
                 BusinessDay.MODIFIED_FOLLOWING: ql.ModifiedFollowing, BusinessDay.PRECEDING: ql.Preceding,
                 BusinessDay.MODIFIED_PRECEDING: ql.ModifiedPreceding}
        for offset in range(366):
            day = date(2024, 1, 1) + timedelta(days=offset)
            for rule, qrule in rules.items():
                expected = qcalendar.adjust(qdate(day), qrule)
                self.assertEqual(adjust(day, rule, calendar), date(expected.year(), expected.month(), expected.dayOfMonth()))

    def test_icma_long_stub(self):
        a, b, c = date(2023, 10, 31), date(2024, 4, 30), date(2024, 10, 31)
        start = date(2024, 1, 31)
        reference = ReferenceSchedule((a, b, c), "semiannual")
        counter = ql.ActualActual(ql.ActualActual.ISMA)
        expected = (counter.yearFraction(qdate(start), qdate(b), qdate(a), qdate(b))
                    + counter.yearFraction(qdate(b), qdate(c), qdate(b), qdate(c)))
        self.assertAlmostEqual(float(year_fraction(start, c, DayCount.ACT_ACT_ICMA, reference)),
                               expected, delta=2e-14)
