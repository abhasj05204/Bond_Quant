from datetime import date
from decimal import Decimal, localcontext
from fractions import Fraction
import unittest

from bondquant.conventions.day_count import ReferenceSchedule, year_fraction
from bondquant.conventions.dates import add_months, is_month_end
from bondquant.domain.conventions import DayCount
from bondquant.domain.errors import InputError
from bondquant.precision import working_context


def ratio(n, d=1):
    with working_context():
        return Decimal(n) / Decimal(d)


class DayCountTests(unittest.TestCase):
    def test_actual_fixed(self):
        for convention, denominator in ((DayCount.ACT_360, 360), (DayCount.ACT_365F, 365)):
            self.assertEqual(year_fraction("2024-02-28", "2024-03-01", convention), ratio(2, denominator))
            self.assertEqual(year_fraction("2024-01-01", "2025-01-01", convention), ratio(366, denominator))

    def test_isda_cross_year(self):
        expected = Fraction(184, 365) + Fraction(182, 366)
        self.assertEqual(year_fraction("2023-07-01", "2024-07-01", DayCount.ACT_ACT_ISDA),
                         ratio(expected.numerator, expected.denominator))
        self.assertEqual(year_fraction("2020-01-01", "2025-01-01", DayCount.ACT_ACT_ISDA), Decimal(5))
        self.assertEqual(year_fraction("9998-12-31", "9999-12-31", DayCount.ACT_ACT_ISDA), Decimal(1))

    def test_thirty_360_february_and_month_end(self):
        cases = [
            ("2024-02-29", "2024-03-31", 30, 31),
            ("2023-02-28", "2024-02-29", 360, 361),
            ("2024-01-29", "2024-01-31", 2, 1),
            ("2024-01-31", "2024-02-29", 29, 29),
            ("2024-02-29", "2024-02-29", 0, 0),
        ]
        for start, end, us, eu in cases:
            with self.subTest(start=start, end=end):
                self.assertEqual(year_fraction(start, end, DayCount.THIRTY_360_US), ratio(us, 360))
                self.assertEqual(year_fraction(start, end, DayCount.THIRTY_E_360), ratio(eu, 360))

    def test_icma_regular_and_long_stub(self):
        reference = ReferenceSchedule(("2023-10-31", "2024-04-30", "2024-10-31"), "semiannual")
        self.assertEqual(year_fraction("2024-04-30", "2024-10-31", DayCount.ACT_ACT_ICMA, reference), Decimal("0.5"))
        expected = Fraction(90, 182 * 2) + Fraction(184, 184 * 2)
        self.assertEqual(year_fraction("2024-01-31", "2024-10-31", DayCount.ACT_ACT_ICMA, reference),
                         ratio(expected.numerator, expected.denominator))

    def test_icma_short_stub(self):
        reference = ReferenceSchedule(("2024-01-31", "2024-07-31"), "semiannual")
        self.assertEqual(year_fraction("2024-04-30", "2024-07-31", DayCount.ACT_ACT_ICMA, reference),
                         ratio(92, 182 * 2))

    def test_invalid_requests(self):
        for convention in DayCount:
            with self.subTest(convention=convention), self.assertRaises(InputError):
                year_fraction("2025-01-01", "2024-01-01", convention)
        with self.assertRaises(InputError):
            year_fraction("2024-01-01", "2024-02-01", DayCount.ACT_ACT_ICMA)
        with self.assertRaises(InputError):
            ReferenceSchedule(("2024-01-01", "2024-01-01"), "semiannual")
        with self.assertRaises(InputError):
            ReferenceSchedule(("2024-01-01", "2024-07-01"), "none")
        ref = ReferenceSchedule(("2024-01-01", "2024-07-01"), "semiannual")
        with self.assertRaises(InputError):
            year_fraction("2023-12-31", "2024-02-01", DayCount.ACT_ACT_ICMA, ref)
        with self.assertRaises(InputError):
            year_fraction("2024-01-01", "2024-02-01", DayCount.ACT_360, ref)

    def test_context_isolation(self):
        expected = year_fraction("2024-01-01", "2024-02-01", DayCount.ACT_365F)
        with localcontext() as ctx:
            ctx.prec = 3
            self.assertEqual(year_fraction("2024-01-01", "2024-02-01", DayCount.ACT_365F), expected)


class DateTests(unittest.TestCase):
    def test_month_end_and_leap(self):
        self.assertTrue(is_month_end(date(2024, 2, 29)))
        self.assertFalse(is_month_end(date(2024, 2, 28)))
        self.assertEqual(add_months(date(2024, 1, 31), 1), date(2024, 2, 29))
        self.assertEqual(add_months(date(2024, 2, 29), 1, True), date(2024, 3, 31))
        self.assertEqual(add_months(date(2024, 2, 29), 1), date(2024, 3, 29))
        self.assertEqual(add_months(date(2024, 1, 30), 2), date(2024, 3, 30))
        self.assertEqual(add_months(date(2024, 1, 31), -1), date(2023, 12, 31))

    def test_date_range(self):
        for anchor, months in ((date.min, -1), (date.max, 1), (date(2024, 1, 1), True)):
            with self.assertRaises(InputError):
                add_months(anchor, months)
