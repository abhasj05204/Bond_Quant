from datetime import date
import unittest

from bondquant.domain.bond import BondTerms
from bondquant.domain.errors import InputError
from bondquant.schedules import generate_schedule
from tests.unit.test_bond_terms import FIXED


def make_bond(**changes):
    return BondTerms.from_mapping(FIXED | changes)


class ScheduleTests(unittest.TestCase):
    def test_regular_semiannual(self):
        periods = generate_schedule(make_bond())
        self.assertEqual(len(periods), 10)
        self.assertEqual(periods[0].start, date(2026, 1, 1))
        self.assertEqual(periods[0].end, date(2026, 7, 1))
        self.assertEqual(periods[-1].end, date(2031, 1, 1))

    def test_frequency_variations(self):
        for frequency, count in (("annual", 5), ("quarterly", 20), ("monthly", 60)):
            self.assertEqual(len(generate_schedule(make_bond(frequency=frequency))), count)

    def test_default_short_first_stub(self):
        periods = generate_schedule(make_bond(issue_date="2026-03-15", day_count="ACT/ACT ICMA"))
        self.assertEqual(periods[0].end, date(2026, 7, 1))
        self.assertEqual(periods[0].reference.boundaries, (date(2026, 1, 1), date(2026, 7, 1)))

    def test_explicit_long_first_stub(self):
        periods = generate_schedule(make_bond(issue_date="2026-03-15", first_coupon_date="2027-01-01",
                                                day_count="ACT/ACT ICMA"))
        self.assertEqual(periods[0].end, date(2027, 1, 1))
        self.assertEqual(len(periods[0].reference.boundaries), 3)

    def test_explicit_short_last_stub(self):
        periods = generate_schedule(make_bond(maturity_date="2030-10-15", penultimate_coupon_date="2030-07-01",
                                                day_count="ACT/ACT ICMA"))
        self.assertEqual(periods[-1].start, date(2030, 7, 1))
        self.assertEqual(periods[-1].reference.boundaries[-1], date(2031, 1, 1))

    def test_explicit_long_last_stub(self):
        periods = generate_schedule(make_bond(maturity_date="2031-04-01", penultimate_coupon_date="2030-07-01",
                                                day_count="ACT/ACT ICMA"))
        self.assertEqual(periods[-1].start, date(2030, 7, 1))
        self.assertEqual(len(periods[-1].reference.boundaries), 3)

    def test_both_stubs_and_end_of_month(self):
        bond = make_bond(issue_date="2026-02-15", maturity_date="2027-10-15",
                         first_coupon_date="2026-04-30", penultimate_coupon_date="2027-04-30",
                         end_of_month=True, day_count="ACT/ACT ICMA")
        periods = generate_schedule(bond)
        self.assertEqual([p.end for p in periods], [date(2026, 4, 30), date(2026, 10, 31),
                                                    date(2027, 4, 30), date(2027, 10, 15)])

    def test_monthly_no_clipping_drift(self):
        periods = generate_schedule(make_bond(issue_date="2024-01-30", maturity_date="2024-04-30",
                                                frequency="monthly"))
        self.assertEqual([p.end.day for p in periods], [29, 30, 30])

    def test_single_coupon_and_zero_coupon(self):
        bond = make_bond(first_coupon_date=FIXED["maturity_date"])
        self.assertEqual(len(generate_schedule(bond)), 1)
        zero = make_bond(kind="zero_coupon", coupon_rate="0", frequency="none")
        self.assertEqual(len(generate_schedule(zero)), 1)

    def test_inconsistent_stub_roll_rejected(self):
        with self.assertRaises(InputError):
            generate_schedule(make_bond(first_coupon_date="2026-04-15", penultimate_coupon_date="2030-07-01"))

    def test_periods_are_contiguous(self):
        periods = generate_schedule(make_bond(issue_date="2026-03-15", maturity_date="2031-02-10"))
        self.assertTrue(all(a.end == b.start for a, b in zip(periods, periods[1:])))
        self.assertTrue(all(p.start < p.end for p in periods))

    def test_explicit_clipped_last_coupon_preserves_roll(self):
        periods = generate_schedule(make_bond(issue_date="2024-01-15", maturity_date="2024-03-20",
                                                first_coupon_date="2024-01-31",
                                                penultimate_coupon_date="2024-02-29",
                                                frequency="monthly", day_count="ACT/ACT ICMA"))
        self.assertEqual([p.end for p in periods], [date(2024, 1, 31), date(2024, 2, 29), date(2024, 3, 20)])
        self.assertEqual(periods[-1].reference.boundaries[-1], date(2024, 3, 31))
