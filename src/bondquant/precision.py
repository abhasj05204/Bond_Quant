from contextlib import contextmanager
from decimal import (Context, Decimal, DivisionByZero, InvalidOperation, Overflow,
                     ROUND_HALF_EVEN, localcontext)
import re

from bondquant.domain.errors import InputError

WORKING_PRECISION = 34
MAX_INPUT_DIGITS = 34
MAX_INPUT_EXPONENT = 24
MIN_INPUT_EXPONENT = -34
MAX_ADJUSTED_EXPONENT = 24
MIN_ADJUSTED_EXPONENT = -18
DECIMAL_PATTERN = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


@contextmanager
def working_context():
    # A caller's decimal settings must not change valuation results.
    with localcontext(Context(prec=WORKING_PRECISION, rounding=ROUND_HALF_EVEN,
                              Emin=-999, Emax=999, capitals=1, clamp=0,
                              flags=[], traps=[InvalidOperation, DivisionByZero, Overflow])) as ctx:
        yield ctx


def decimal_value(value: object, field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise InputError(field, "expected an exact decimal string, integer or Decimal")
    if isinstance(value, str) and (len(value) > 96 or not DECIMAL_PATTERN.fullmatch(value)):
        raise InputError(field, "invalid decimal representation")
    if isinstance(value, int) and value.bit_length() > 116:
        raise InputError(field, "decimal input exceeds supported range")
    try:
        number = Decimal(value)
    except (InvalidOperation, ValueError):
        raise InputError(field, "invalid decimal representation") from None
    if not number.is_finite():
        raise InputError(field, "must be finite")
    parts = number.as_tuple()
    if (len(parts.digits) > MAX_INPUT_DIGITS
            or not MIN_INPUT_EXPONENT <= parts.exponent <= MAX_INPUT_EXPONENT
            or (number and not MIN_ADJUSTED_EXPONENT <= number.adjusted() <= MAX_ADJUSTED_EXPONENT)):
        raise InputError(field, "decimal input exceeds supported precision or range")
    return number if number else Decimal(0)


def working_decimal(value: object, field: str) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise InputError(field, "expected a finite Decimal")
    if value:
        parts = value.as_tuple()
        if (len(parts.digits) > WORKING_PRECISION or not -1032 <= parts.exponent <= 999
                or value.adjusted() > 999):
            raise InputError(field, "decimal output exceeds working range")
    return value


def decimal_text(value: Decimal) -> str:
    value = working_decimal(value, "amount")
    if not value:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def round_amount(value: Decimal, places: int = 2) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise InputError("amount", "expected a finite Decimal")
    if type(places) is not int or not 0 <= places <= 8:
        raise InputError("places", "expected an integer between 0 and 8")
    quantum = Decimal((0, (1,), -places))
    with working_context():
        try:
            result = value.quantize(quantum)
        except InvalidOperation:
            raise InputError("amount", "amount exceeds output precision") from None
    return result.copy_abs() if not result else result
