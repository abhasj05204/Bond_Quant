from decimal import Decimal, DecimalException

from bondquant.domain.errors import InputError
from bondquant.elasticity.model import DemandModel
from bondquant.precision import decimal_value, decimal_text, working_context, working_decimal
from bondquant.pricing.engine import PricingResult

DEFAULT_CHANGES = (-10, -5, 0, 5, 10)


def price_scenarios(model: DemandModel, base_price: Decimal, changes=DEFAULT_CHANGES,
                    *, extrapolate: bool = False) -> dict:
    if not isinstance(model, DemandModel):
        raise InputError("model", "expected DemandModel")
    if type(extrapolate) is not bool:
        raise InputError("extrapolate", "expected boolean")
    base_price = working_decimal(base_price, "base_price")
    if not isinstance(changes, (tuple, list)) or not 1 <= len(changes) <= 201:
        raise InputError("changes", "expected 1 to 201 price changes")
    baseline = model.predict(base_price, extrapolate=extrapolate)
    rows = []
    with working_context():
        for raw in changes:
            change = decimal_value(raw, "change_pct")
            row = {"price_change_pct": decimal_text(change)}
            try:
                if not -100 < change <= 1000:
                    raise InputError("change_pct", "expected greater than -100 and at most 1000")
                price = base_price * (1 + change/100)
                quantity = model.predict(price, extrapolate=extrapolate)
                row.update(price=decimal_text(price), quantity=decimal_text(quantity),
                           quantity_change_pct=decimal_text((quantity/baseline-1)*100),
                           extrapolated=not model.min_price <= price <= model.max_price)
            except InputError as exc:
                row["error"] = exc.as_dict()
            except DecimalException:
                row["error"] = InputError("scenario", "numerical range exceeded", "numerical_range").as_dict()
            rows.append(row)
    return {"model": model.as_dict(), "base_price": decimal_text(base_price),
            "base_quantity": decimal_text(baseline),
            "baseline_extrapolated": not model.min_price <= base_price <= model.max_price,
            "scenarios": rows}


def bond_price_scenarios(model: DemandModel, pricing: PricingResult, changes=DEFAULT_CHANGES,
                         *, extrapolate: bool = False) -> dict:
    if not isinstance(model, DemandModel):
        raise InputError("model", "expected DemandModel")
    if not isinstance(pricing, PricingResult):
        raise InputError("pricing", "expected PricingResult")
    bond = pricing.request.bond
    if (model.dataset.bond_id, model.dataset.currency) != (bond.bond_id, bond.currency):
        raise InputError("dataset", "demand instrument and currency must match priced bond")
    if model.dataset.observations[-1].date > pricing.request.valuation_date:
        raise InputError("observations", "demand dataset contains future observations")
    with working_context():
        amount = (pricing.amounts.clean_price if model.dataset.price_basis == "clean_per_100"
                  else pricing.amounts.dirty_price)
        price = amount / bond.face_value * 100
    return price_scenarios(model, price, changes, extrapolate=extrapolate)
