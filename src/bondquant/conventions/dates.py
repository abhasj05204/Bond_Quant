from calendar import monthrange
from datetime import date

from bondquant.domain.errors import InputError
from bondquant.domain.validation import date_value


def is_month_end(value: date) -> bool:
    value = date_value(value, "date")
    return value.day == monthrange(value.year, value.month)[1]


def add_months(anchor: date, months: int, end_of_month: bool = False) -> date:
    """Shift from the original anchor, not a previously clipped date."""
    anchor = date_value(anchor, "anchor")
    if type(months) is not int or type(end_of_month) is not bool:
        raise InputError("months", "expected integer months and a boolean EOM rule")
    index = (anchor.year - 1) * 12 + anchor.month - 1 + months
    if not 0 <= index < 9999 * 12:
        raise InputError("months", "date exceeds supported calendar range")
    year, month = divmod(index, 12)
    year += 1
    month += 1
    last = monthrange(year, month)[1]
    day = last if end_of_month and is_month_end(anchor) else min(anchor.day, last)
    return date(year, month, day)
