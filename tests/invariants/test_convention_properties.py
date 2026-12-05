from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from random import Random
import unittest

from bondquant.conventions import ReferenceSchedule, year_fraction
from bondquant.domain.conventions import DayCount
from bondquant.domain.errors import InputError
from bondquant.precision import working_context


class ConventionInvariants(unittest.TestCase):
    def test_actual_conventions_additivity(self):
        random = Random(2026)
        anchor = date(1900, 1, 1)
        with working_context():
            for _ in range(500):
                a = anchor + timedelta(days=random.randrange(70000))
                b = a + timedelta(days=random.randrange(2000))
                c = b + timedelta(days=random.randrange(2000))
                for rule in (DayCount.ACT_360, DayCount.ACT_365F, DayCount.ACT_ACT_ISDA):
                    whole = year_fraction(a, c, rule)
                    split = year_fraction(a, b, rule) + year_fraction(b, c, rule)
                    self.assertLessEqual(abs(whole - split), Decimal("1e-31"))
                    self.assertGreaterEqual(whole, 0)
                    self.assertEqual(year_fraction(a, a, rule), 0)

    def test_icma_additivity(self):
        ref = ReferenceSchedule(("2023-10-31", "2024-04-30", "2024-10-31", "2025-04-30"), "semiannual")
        with working_context():
            whole = year_fraction("2023-12-01", "2025-02-01", DayCount.ACT_ACT_ICMA, ref)
            split = (year_fraction("2023-12-01", "2024-08-03", DayCount.ACT_ACT_ICMA, ref)
                     + year_fraction("2024-08-03", "2025-02-01", DayCount.ACT_ACT_ICMA, ref))
            self.assertLessEqual(abs(whole - split), Decimal("1e-32"))
        self.assertEqual(year_fraction("2023-10-31", "2025-04-30", DayCount.ACT_ACT_ICMA, ref), Decimal("1.5"))

    def test_reference_rejects_nonregular_periods(self):
        for boundaries in (("2024-01-01", "2024-02-01"), ("2024-01-01", "2024-07-15")):
            with self.assertRaises(InputError):
                ReferenceSchedule(boundaries, "semiannual")

    def test_thirty_360_not_universally_additive(self):
        # US February adjustments depend on both endpoints.
        with working_context():
            a = year_fraction("2024-01-31", "2024-02-29", DayCount.THIRTY_360_US)
            b = year_fraction("2024-02-29", "2024-03-31", DayCount.THIRTY_360_US)
            whole = year_fraction("2024-01-31", "2024-03-31", DayCount.THIRTY_360_US)
            self.assertNotEqual(a + b, whole)

    def test_icma_rejects_roll_drift_after_february(self):
        with self.assertRaises(InputError):
            ReferenceSchedule(("2024-01-31", "2024-02-29", "2024-03-29"), "monthly")
        reference = ReferenceSchedule(("2024-01-30", "2024-02-29", "2024-03-30"), "monthly")
        self.assertEqual(len(reference.boundaries), 3)
