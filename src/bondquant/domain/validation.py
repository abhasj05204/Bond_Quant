from collections.abc import Mapping
from datetime import date
from enum import StrEnum
import re

from bondquant.domain.errors import InputError


def date_value(value: object, field: str) -> date:
    if type(value) is date:
        return value
    if isinstance(value, str):
        try:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() == value:
                return parsed
        except ValueError:
            pass
    raise InputError(field, "expected a date in YYYY-MM-DD format")


def identifier(value: object, field: str) -> str:
    if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value):
        return value
    raise InputError(field, "expected a nonempty identifier (maximum 128 characters)")


def currency_code(value: object) -> str:
    if isinstance(value, str) and re.fullmatch(r"[A-Z]{3}", value):
        return value
    raise InputError("currency", "expected a three-letter uppercase currency code")


def enum_value(enum: type[StrEnum], value: object, field: str):
    if isinstance(value, enum):
        return value
    if isinstance(value, str):
        try:
            return enum(value)
        except ValueError:
            pass
    raise InputError(field, "supported values: " + ", ".join(member.value for member in enum),
                     "unsupported_convention")


def fields(data: object, required: set[str], optional: set[str], field: str) -> dict:
    if not isinstance(data, Mapping) or any(not isinstance(key, str) for key in data):
        raise InputError(field, "expected an object with string keys")
    missing = required - data.keys()
    if missing:
        raise InputError(field, "missing fields: " + ", ".join(sorted(missing)), "missing_field")
    unknown = data.keys() - required - optional
    if unknown:
        raise InputError(field, "unknown fields: " + ", ".join(sorted(unknown)), "unknown_field")
    return dict(data)
