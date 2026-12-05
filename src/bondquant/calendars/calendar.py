from dataclasses import dataclass
from datetime import date
from types import MappingProxyType
from collections.abc import Mapping

from bondquant.domain.errors import InputError
from bondquant.domain.validation import date_value, fields, identifier


@dataclass(frozen=True, slots=True)
class HolidayCalendar:
    calendar_id: str
    holidays: frozenset[date] = frozenset()
    weekends: frozenset[int] = frozenset({5, 6})
    valid_from: date = date.min
    valid_through: date = date.max

    def __post_init__(self):
        object.__setattr__(self, "calendar_id", identifier(self.calendar_id, "calendar_id"))
        start = date_value(self.valid_from, "valid_from")
        end = date_value(self.valid_through, "valid_through")
        if start > end:
            raise InputError("valid_through", "must not precede valid_from")
        if not isinstance(self.weekends, (list, tuple, set, frozenset)):
            raise InputError("weekends", "expected weekday collection")
        if any(type(day) is not int or not 0 <= day <= 6 for day in self.weekends):
            raise InputError("weekends", "weekday must be an integer from 0 to 6")
        weekends = frozenset(self.weekends)
        if len(weekends) == 7:
            raise InputError("weekends", "at least one weekday must be open")
        if not isinstance(self.holidays, (list, tuple, set, frozenset)) or len(self.holidays) > 50000:
            raise InputError("holidays", "expected at most 50000 dates")
        holidays = frozenset(date_value(day, "holidays") for day in self.holidays)
        if any(not start <= day <= end for day in holidays):
            raise InputError("holidays", "holiday outside calendar coverage")
        object.__setattr__(self, "valid_from", start)
        object.__setattr__(self, "valid_through", end)
        object.__setattr__(self, "weekends", weekends)
        object.__setattr__(self, "holidays", holidays)

    def is_business_day(self, day: date) -> bool:
        day = date_value(day, "date")
        if not self.valid_from <= day <= self.valid_through:
            raise InputError("date", f"outside {self.calendar_id} calendar coverage", "calendar_coverage")
        return day.weekday() not in self.weekends and day not in self.holidays

    @classmethod
    def from_mapping(cls, data: object) -> "HolidayCalendar":
        return cls(**fields(data, {"calendar_id", "holidays", "valid_from", "valid_through"},
                            {"weekends"}, "calendar"))


class CalendarRegistry:
    def __init__(self, calendars=()):
        entries = {"WEEKENDS": HolidayCalendar("WEEKENDS")}
        for calendar in calendars:
            if not isinstance(calendar, HolidayCalendar):
                raise InputError("calendar", "expected HolidayCalendar")
            if calendar.calendar_id in entries:
                raise InputError("calendar_id", "duplicate or reserved calendar identifier")
            entries[calendar.calendar_id] = calendar
        self._entries = MappingProxyType(entries)

    def resolve(self, calendar_id: str) -> HolidayCalendar:
        calendar_id = identifier(calendar_id, "calendar_id")
        try:
            return self._entries[calendar_id]
        except KeyError:
            raise InputError("calendar_id", f"unknown calendar {calendar_id}", "unknown_calendar") from None
