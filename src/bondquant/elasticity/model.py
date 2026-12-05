from dataclasses import dataclass
from decimal import Decimal, DecimalException

from bondquant.domain.errors import InputError
from bondquant.elasticity.data import DemandDataset
from bondquant.precision import decimal_text, working_context, working_decimal


@dataclass(frozen=True, slots=True)
class DemandModel:
    dataset: DemandDataset
    elasticity: Decimal
    mean_log_price: Decimal
    mean_log_quantity: Decimal
    r_squared: Decimal | None
    residual_rmse: Decimal
    slope_standard_error: Decimal
    min_price: Decimal
    max_price: Decimal

    def predict(self, price: Decimal, *, extrapolate: bool = False) -> Decimal:
        if type(extrapolate) is not bool:
            raise InputError("extrapolate", "expected boolean")
        price = working_decimal(price, "price")
        if price <= 0:
            raise InputError("price", "expected positive price")
        if not extrapolate and not self.min_price <= price <= self.max_price:
            raise InputError("price", "outside observed price range", "demand_coverage")
        with working_context():
            try:
                result = (self.mean_log_quantity + self.elasticity *
                          (price.ln() - self.mean_log_price)).exp()
            except DecimalException:
                raise InputError("quantity", "prediction exceeds numerical range", "numerical_range") from None
            if result <= 0 or not result.is_finite():
                raise InputError("quantity", "prediction exceeds numerical range", "numerical_range")
            return result

    def as_dict(self):
        with working_context():
            intercept = self.mean_log_quantity - self.elasticity * self.mean_log_price
            return {"bond_id": self.dataset.bond_id, "currency": self.dataset.currency,
                    "source": self.dataset.source, "price_basis": self.dataset.price_basis,
                    "sample_count": len(self.dataset.observations),
                    "elasticity": decimal_text(self.elasticity),
                    "intercept": decimal_text(intercept),
                    "r_squared": None if self.r_squared is None else decimal_text(self.r_squared),
                    "log_residual_rmse": decimal_text(self.residual_rmse),
                    "slope_standard_error": decimal_text(self.slope_standard_error),
                    "min_price": decimal_text(self.min_price), "max_price": decimal_text(self.max_price),
                    "model": "constant_elasticity_log_ols"}


def fit_demand(dataset: DemandDataset) -> DemandModel:
    if not isinstance(dataset, DemandDataset):
        raise InputError("dataset", "expected DemandDataset")
    with working_context():
        try:
            n = len(dataset.observations)
            xs = [row.price.ln() for row in dataset.observations]
            ys = [row.quantity.ln() for row in dataset.observations]
            mx, my = sum(xs) / n, sum(ys) / n
            centered = [(x - mx, y - my) for x, y in zip(xs, ys)]
            sxx = sum(x*x for x, _ in centered)
            if sxx <= Decimal("1e-40"):
                raise InputError("observations", "insufficient log-price variation", "unidentifiable_elasticity")
            constant_quantity = len({r.quantity for r in dataset.observations}) == 1
            slope = Decimal(0) if constant_quantity else sum(x*y for x, y in centered) / sxx
            sse = Decimal(0) if constant_quantity else sum((y - slope*x)**2 for x, y in centered)
            sst = sum(y*y for _, y in centered)
            r2 = None if constant_quantity else 1 - sse/sst
            return DemandModel(dataset, slope, mx, my, r2, (sse/n).sqrt(),
                               (sse/(n-2)/sxx).sqrt(),
                               min(r.price for r in dataset.observations),
                               max(r.price for r in dataset.observations))
        except DecimalException:
            raise InputError("observations", "regression exceeds numerical range", "numerical_range") from None
