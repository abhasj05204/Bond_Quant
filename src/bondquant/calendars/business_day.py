from datetime import date, timedelta

from bondquant.calendars.calendar import HolidayCalendar
from bondquant.domain.conventions import BusinessDay
from bondquant.domain.errors import InputError
from bondquant.domain.validation import date_value, enum_value

MAX_SEARCH_DAYS = 366


def _walk(day: date, direction: int, calendar: HolidayCalendar,
          stay_in_month: bool = False) -> date | None:
    origin = (day.year, day.month)
    for _ in range(MAX_SEARCH_DAYS):
        try:
            day += timedelta(days=direction)
        except OverflowError:
            if stay_in_month:
                return None
            raise InputError("date", "adjusted date exceeds calendar range") from None
        if stay_in_month and (day.year, day.month) != origin:
            return None
        if calendar.is_business_day(day):
            return day
    raise InputError("calendar", "no business day within 366 days", "calendar_exhausted")


def adjust(day: date, convention: BusinessDay, calendar: HolidayCalendar) -> date:
    day = date_value(day, "date")
    convention = enum_value(BusinessDay, convention, "business_day")
    if not isinstance(calendar, HolidayCalendar):
        raise InputError("calendar", "expected HolidayCalendar")
    if convention == BusinessDay.UNADJUSTED:
        return day
    if calendar.is_business_day(day):
        return day
    direction = 1 if convention in (BusinessDay.FOLLOWING, BusinessDay.MODIFIED_FOLLOWING) else -1
    modified = convention in (BusinessDay.MODIFIED_FOLLOWING, BusinessDay.MODIFIED_PRECEDING)
    result = _walk(day, direction, calendar, stay_in_month=modified)
    if result is None:
        result = _walk(day, -direction, calendar)
    return result
