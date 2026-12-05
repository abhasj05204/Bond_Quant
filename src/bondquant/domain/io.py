import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from bondquant.domain.errors import InputError
from bondquant.domain.request import PricingRequest
from bondquant.precision import decimal_text

MAX_REQUEST_BYTES = 2 * 1024 * 1024


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(key, "duplicate JSON field", "duplicate_field")
        result[key] = value
    return result


def _reject_constant(value):
    raise InputError("request", f"nonfinite JSON value: {value}")


def load_request(path: Path) -> PricingRequest:
    with path.open("rb") as source:
        raw = source.read(MAX_REQUEST_BYTES + 1)
    if len(raw) > MAX_REQUEST_BYTES:
        raise InputError("request", "file exceeds 2 MiB limit", "request_too_large")
    try:
        data = json.loads(raw.decode("utf-8"), parse_float=Decimal,
                          parse_constant=_reject_constant, object_pairs_hook=_unique_keys)
    except InputError:
        raise
    except (ValueError, InvalidOperation, RecursionError):
        raise InputError("request", "invalid JSON document", "invalid_json") from None
    return PricingRequest.from_mapping(data)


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
