from datetime import date, timedelta
from dataclasses import FrozenInstanceError
import unittest

from bondquant.calendars import CalendarRegistry, HolidayCalendar, adjust
from bondquant.domain.conventions import BusinessDay
from bondquant.domain.errors import InputError


class CalendarTests(unittest.TestCase):
    def setUp(self):
        self.calendar = CalendarRegistry().resolve("WEEKENDS")

    def test_weekend_adjustments(self):
        expected = {"unadjusted": "2024-08-31", "following": "2024-09-02",
                    "modified_following": "2024-08-30", "preceding": "2024-08-30",
                    "modified_preceding": "2024-08-30"}
        for rule, result in expected.items():
            self.assertEqual(adjust("2024-08-31", rule, self.calendar).isoformat(), result)
        self.assertEqual(adjust("2024-09-01", "modified_preceding", self.calendar), date(2024, 9, 2))

    def test_holiday_and_custom_weekend(self):
        cal = HolidayCalendar.from_mapping({"calendar_id": "DEMO", "holidays": ["2024-09-02"],
                                           "valid_from": "2024-01-01", "valid_through": "2024-12-31"})
        self.assertEqual(adjust("2024-08-31", "following", cal), date(2024, 9, 3))
        self.assertEqual(adjust("2024-09-01", "modified_preceding", cal), date(2024, 9, 3))
        custom = HolidayCalendar("FRI-SAT", weekends={4, 5})
        self.assertEqual(adjust("2024-08-30", "following", custom), date(2024, 9, 1))
        self.assertFalse(cal.is_business_day("2024-09-02"))
        with self.assertRaises(FrozenInstanceError):
            cal.holidays = frozenset()

    def test_registry_and_coverage(self):
        cal = HolidayCalendar("LIMITED", valid_from=date(2024, 8, 1), valid_through=date(2024, 8, 31))
        registry = CalendarRegistry([cal])
        self.assertIs(registry.resolve("LIMITED"), cal)
        self.assertEqual(adjust("2024-08-31", "modified_following", cal), date(2024, 8, 30))
        with self.assertRaises(InputError) as error:
            adjust("2024-08-31", "following", cal)
        self.assertEqual(error.exception.code, "calendar_coverage")
        with self.assertRaises(InputError):
            registry.resolve("MISSING")
        with self.assertRaises(InputError):
            CalendarRegistry([cal, cal])

    def test_invalid_calendar(self):
        for kwargs in ({"weekends": range(7)}, {"weekends": set(range(7))}, {"weekends": [True]},
                       {"weekends": [7]}, {"holidays": ["2024-02-30"]},
                       {"valid_from": "2024-12-31", "valid_through": "2024-01-01"},
                       {"holidays": ["2023-12-31"], "valid_from": "2024-01-01"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(InputError):
                HolidayCalendar("INVALID", **kwargs)

    def test_bounded_search(self):
        start = date(2024, 1, 1)
        cal = HolidayCalendar("CLOSED", holidays=[start + timedelta(days=i) for i in range(367)])
        with self.assertRaises(InputError) as error:
            adjust(start, "following", cal)
        self.assertEqual(error.exception.code, "calendar_exhausted")

    def test_adjustment_properties(self):
        start = date(2024, 1, 1)
        for offset in range(366):
            day = start + timedelta(days=offset)
            for rule in BusinessDay:
                result = adjust(day, rule, self.calendar)
                self.assertEqual(adjust(result, rule, self.calendar), result)
                if rule != BusinessDay.UNADJUSTED:
                    self.assertTrue(self.calendar.is_business_day(result))
                if rule == BusinessDay.FOLLOWING:
                    self.assertGreaterEqual(result, day)
                elif rule == BusinessDay.PRECEDING:
                    self.assertLessEqual(result, day)
                elif rule != BusinessDay.UNADJUSTED:
                    self.assertEqual(result.month, day.month)

    def test_modified_adjustment_at_date_bounds(self):
        calendar = HolidayCalendar("EDGE", holidays={date.max, date.min})
        self.assertEqual(adjust(date.max, "modified_following", calendar), date(9999, 12, 30))
        self.assertEqual(adjust(date.min, "modified_preceding", calendar), date(1, 1, 2))
        with self.assertRaises(InputError):
            adjust(date.max, "following", calendar)

    def test_fully_closed_month_falls_back(self):
        calendar = HolidayCalendar("CLOSED-AUGUST", holidays={date(2024, 8, day) for day in range(1, 32)})
        self.assertEqual(adjust("2024-08-15", "modified_following", calendar), date(2024, 7, 31))
