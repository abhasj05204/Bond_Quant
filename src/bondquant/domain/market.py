from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from bondquant.domain.conventions import Compounding, CouponFrequency, DayCount
from bondquant.domain.errors import InputError
from bondquant.domain.validation import currency_code, date_value, enum_value, fields, identifier
from bondquant.precision import decimal_value


def rate_value(value: object, field: str) -> Decimal:
    rate = decimal_value(value, field)
    if not -10 <= rate <= 10:
        raise InputError(field, "annual rate must be between -10 and 10")
    return rate


@dataclass(frozen=True, slots=True)
class RateConvention:
    compounding: Compounding = Compounding.PERIODIC
    frequency: CouponFrequency | None = CouponFrequency.ANNUAL

    def __post_init__(self):
        object.__setattr__(self, "compounding", enum_value(Compounding, self.compounding, "compounding"))
        if self.frequency is not None:
            object.__setattr__(self, "frequency", enum_value(CouponFrequency, self.frequency, "compounding_frequency"))
        if self.compounding == Compounding.PERIODIC:
            if self.frequency is None or self.frequency == CouponFrequency.NONE:
                raise InputError("compounding_frequency", "periodic rates require a positive frequency")
        elif self.frequency is not None:
            raise InputError("compounding_frequency", "only periodic rates have a frequency")

    def validate_rate(self, value: object, field: str) -> Decimal:
        rate = rate_value(value, field)
        if self.compounding == Compounding.PERIODIC and rate <= -self.frequency.payments_per_year:
            raise InputError(field, "periodic discount base must be positive")
        return rate

    @classmethod
    def from_mapping(cls, data: object) -> "RateConvention":
        values = fields(data, {"compounding"}, {"frequency"}, "rate_convention")
        if "frequency" not in values and values["compounding"] != Compounding.PERIODIC:
            values["frequency"] = None
        return cls(**values)


@dataclass(frozen=True, slots=True)
class CurvePoint:
    maturity_date: date
    zero_rate: Decimal

    def __post_init__(self):
        object.__setattr__(self, "maturity_date", date_value(self.maturity_date, "curve.maturity_date"))
        object.__setattr__(self, "zero_rate", rate_value(self.zero_rate, "curve.zero_rate"))

    @classmethod
    def from_mapping(cls, data: object) -> "CurvePoint":
        return cls(**fields(data, {"maturity_date", "zero_rate"}, set(), "curve_point"))


@dataclass(frozen=True, slots=True)
class MarketSnapshot:
    snapshot_id: str
    as_of_date: date
    currency: str
    points: tuple[CurvePoint, ...]
    day_count: DayCount = DayCount.ACT_365F
    rate_convention: RateConvention = RateConvention()
    source: str = "provided"
    extrapolation: str = "reject"

    def __post_init__(self):
        object.__setattr__(self, "snapshot_id", identifier(self.snapshot_id, "snapshot_id"))
        object.__setattr__(self, "as_of_date", date_value(self.as_of_date, "as_of_date"))
        object.__setattr__(self, "currency", currency_code(self.currency))
        object.__setattr__(self, "day_count", enum_value(DayCount, self.day_count, "curve.day_count"))
        if self.day_count == DayCount.ACT_ACT_ICMA:
            raise InputError("curve.day_count", "ACT/ACT ICMA requires a coupon reference schedule")
        if self.extrapolation not in ("reject", "flat_zero"):
            raise InputError("extrapolation", "expected reject or flat_zero")
        if self.source not in ("provided", "synthetic"):
            raise InputError("source", "expected provided or synthetic")
        if not isinstance(self.rate_convention, RateConvention):
            raise InputError("rate_convention", "expected a RateConvention")
        if not isinstance(self.points, (list, tuple)) or not 1 <= len(self.points) <= 10000:
            raise InputError("points", "expected 1 to 10000 curve points")
        object.__setattr__(self, "points", tuple(self.points))
        previous = self.as_of_date
        for point in self.points:
            if not isinstance(point, CurvePoint):
                raise InputError("points", "expected CurvePoint entries")
            if point.maturity_date <= previous:
                raise InputError("points", "maturities must be strictly increasing and after the snapshot date")
            self.rate_convention.validate_rate(point.zero_rate, "curve.zero_rate")
            previous = point.maturity_date

    @classmethod
    def from_mapping(cls, data: object) -> "MarketSnapshot":
        values = fields(data, {"snapshot_id", "as_of_date", "currency", "points"},
                        {"day_count", "rate_convention", "source", "extrapolation"}, "market")
        points = values["points"]
        if not isinstance(points, (list, tuple)) or not 1 <= len(points) <= 10000:
            raise InputError("points", "expected 1 to 10000 curve points")
        values["points"] = tuple(CurvePoint.from_mapping(point) for point in points)
        if "rate_convention" in values:
            values["rate_convention"] = RateConvention.from_mapping(values["rate_convention"])
        return cls(**values)
