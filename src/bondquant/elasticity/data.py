from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from bondquant.domain.errors import InputError
from bondquant.domain.validation import date_value, identifier, currency_code, fields
from bondquant.precision import decimal_value


@dataclass(frozen=True, slots=True)
class Observation:
    date: date
    price: Decimal
    quantity: Decimal

    def __post_init__(self):
        object.__setattr__(self, "date", date_value(self.date, "date"))
        for name in ("price", "quantity"):
            value = decimal_value(getattr(self, name), name)
            if value <= 0:
                raise InputError(name, "expected positive value")
            object.__setattr__(self, name, value)


@dataclass(frozen=True, slots=True)
class DemandDataset:
    bond_id: str
    currency: str
    source: str
    price_basis: str
    observations: tuple[Observation, ...]

    def __post_init__(self):
        object.__setattr__(self, "bond_id", identifier(self.bond_id, "bond_id"))
        object.__setattr__(self, "currency", currency_code(self.currency))
        if self.source not in ("synthetic", "provided"):
            raise InputError("source", "expected synthetic or provided")
        if self.price_basis not in ("clean_per_100", "dirty_per_100"):
            raise InputError("price_basis", "expected clean_per_100 or dirty_per_100")
        if not isinstance(self.observations, (list, tuple)) or not 3 <= len(self.observations) <= 10000:
            raise InputError("observations", "expected 3 to 10000 observations")
        rows = tuple(self.observations)
        if any(not isinstance(row, Observation) for row in rows):
            raise InputError("observations", "expected Observation entries")
        if any(a.date >= b.date for a, b in zip(rows, rows[1:])):
            raise InputError("observations", "dates must be strictly increasing")
        if len({row.price for row in rows}) < 2:
            raise InputError("observations", "price variation required", "unidentifiable_elasticity")
        object.__setattr__(self, "observations", rows)

    @classmethod
    def from_mapping(cls, data):
        values = fields(data, {"bond_id", "currency", "source", "price_basis", "observations"}, set(), "dataset")
        rows = values["observations"]
        if not isinstance(rows, (tuple, list)) or not 3 <= len(rows) <= 10000:
            raise InputError("observations", "expected 3 to 10000 observations")
        values["observations"] = tuple(Observation(**fields(row, {"date", "price", "quantity"}, set(),
                                                             "observation")) for row in rows)
        return cls(**values)
