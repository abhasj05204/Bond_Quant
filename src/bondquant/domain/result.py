from dataclasses import dataclass
from decimal import Decimal

from bondquant.domain.errors import InputError
from bondquant.precision import decimal_text, working_context


@dataclass(frozen=True, slots=True)
class PriceAmounts:
    """Amounts in bond currency, not percentages of face value."""
    dirty_price: Decimal
    accrued_interest: Decimal

    def __post_init__(self):
        for name in ("dirty_price", "accrued_interest"):
            value = getattr(self, name)
            if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
                raise InputError(name, "expected a nonnegative finite Decimal")
        if not self.dirty_price:
            raise InputError("dirty_price", "must be positive for a live bond")

    @property
    def clean_price(self) -> Decimal:
        with working_context():
            return self.dirty_price - self.accrued_interest

    def as_dict(self) -> dict[str, str]:
        return {"dirty_price": decimal_text(self.dirty_price),
                "accrued_interest": decimal_text(self.accrued_interest),
                "clean_price": decimal_text(self.clean_price)}
