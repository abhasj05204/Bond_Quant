import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from bondquant.domain.errors import InputError
from bondquant.domain.request import PricingRequest
from bondquant.precision import decimal_text

MAX_REQUEST_BYTES = 2 * 1024 * 1024
MAX_JSON_DEPTH = 32


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(key, "duplicate JSON field", "duplicate_field")
        result[key] = value
    return result


def _parse_integer(value: str) -> int:
    # Bound conversion even when the host disables Python's integer digit limit.
    if len(value.lstrip('-')) > 1000:
        raise InputError("request", "JSON integer exceeds supported length", "invalid_json")
    return int(value)


def _reject_constant(value):
    raise InputError("request", f"nonfinite JSON value: {value}")


def _check_depth(text: str) -> None:
    depth = 0
    in_string = False
    escaped = False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise InputError("request", "JSON nesting exceeds 32 levels", "invalid_json")
        elif char in "]}":
            depth -= 1
            if depth < 0:
                raise InputError("request", "invalid JSON nesting", "invalid_json")


def load_json(path: Path, *, max_bytes: int = MAX_REQUEST_BYTES) -> object:
    with path.open("rb") as source:
        raw = source.read(max_bytes + 1)
    return decode_json(raw, max_bytes=max_bytes)


def decode_json(raw: bytes, *, max_bytes: int = MAX_REQUEST_BYTES) -> object:
    if len(raw) > max_bytes:
        raise InputError("request", f"input exceeds {max_bytes} byte limit", "request_too_large")
    try:
        text = raw.decode("utf-8")
        _check_depth(text)
        data = json.loads(text, parse_float=Decimal, parse_int=_parse_integer,
                          parse_constant=_reject_constant, object_pairs_hook=_unique_keys)
    except InputError:
        raise
    except (ValueError, InvalidOperation, RecursionError):
        raise InputError("request", "invalid JSON document", "invalid_json") from None
    return data


def load_request(path: Path) -> PricingRequest:
    return PricingRequest.from_mapping(load_json(path))


def request_summary(request: PricingRequest) -> dict[str, str]:
    bond = request.bond
    result = {
        "status": "validated",
        "bond_id": bond.bond_id,
        "kind": bond.kind.value,
        "currency": bond.currency,
        "face_value": decimal_text(bond.face_value),
        "coupon_rate": decimal_text(bond.coupon_rate),
        "valuation_date": request.valuation_date.isoformat(),
        "settlement_date": request.settlement_date.isoformat(),
    }
    if request.market is not None:
        result.update(pricing_mode="curve", market_snapshot_id=request.market.snapshot_id,
                      market_source=request.market.source, credit_spread=decimal_text(request.credit_spread))
    else:
        result.update(pricing_mode="yield", yield_rate=decimal_text(request.yield_rate),
                      yield_frequency=request.yield_frequency.value)
    return result
