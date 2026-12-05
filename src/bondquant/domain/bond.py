from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from bondquant.domain.conventions import BondKind, BusinessDay, CouponFrequency, DayCount
from bondquant.domain.errors import InputError
from bondquant.domain.validation import currency_code, date_value, enum_value, fields, identifier
from bondquant.precision import decimal_value


@dataclass(frozen=True, slots=True)
class BondTerms:
    bond_id: str
    currency: str
    kind: BondKind
    face_value: Decimal
    coupon_rate: Decimal
    issue_date: date
    maturity_date: date
    frequency: CouponFrequency
    day_count: DayCount
    redemption_factor: Decimal = Decimal("1")
    business_day: BusinessDay = BusinessDay.UNADJUSTED
    calendar_id: str = "WEEKENDS"
    end_of_month: bool = False
    first_coupon_date: date | None = None
    penultimate_coupon_date: date | None = None

    def __post_init__(self):
        object.__setattr__(self, "bond_id", identifier(self.bond_id, "bond_id"))
        object.__setattr__(self, "currency", currency_code(self.currency))
        for name, enum in (("kind", BondKind), ("frequency", CouponFrequency),
                           ("day_count", DayCount), ("business_day", BusinessDay)):
            object.__setattr__(self, name, enum_value(enum, getattr(self, name), name))
        for name in ("face_value", "coupon_rate", "redemption_factor"):
            object.__setattr__(self, name, decimal_value(getattr(self, name), name))
        for name in ("issue_date", "maturity_date"):
            object.__setattr__(self, name, date_value(getattr(self, name), name))
        for name in ("first_coupon_date", "penultimate_coupon_date"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, date_value(value, name))
        object.__setattr__(self, "calendar_id", identifier(self.calendar_id, "calendar_id"))
        if type(self.end_of_month) is not bool:
            raise InputError("end_of_month", "expected a boolean")
        if self.face_value <= 0:
            raise InputError("face_value", "must be positive")
        if not 0 <= self.coupon_rate <= 10:
            raise InputError("coupon_rate", "must be an annual fraction between 0 and 10")
        if self.redemption_factor <= 0:
            raise InputError("redemption_factor", "must be positive")
        if self.issue_date >= self.maturity_date:
            raise InputError("maturity_date", "must be after the issue date")
        if self.kind == BondKind.ZERO:
            if self.coupon_rate != 0 or self.frequency != CouponFrequency.NONE:
                raise InputError("coupon_rate", "zero-coupon bonds require zero coupon and frequency none")
            if self.first_coupon_date or self.penultimate_coupon_date or self.end_of_month:
                raise InputError("schedule", "zero-coupon bonds do not have coupon schedule rules")
            if self.day_count == DayCount.ACT_ACT_ICMA:
                raise InputError("day_count", "ACT/ACT ICMA requires a coupon reference schedule")
        else:
            if self.coupon_rate <= 0 or self.frequency == CouponFrequency.NONE:
                raise InputError("coupon_rate", "fixed-rate bonds require a positive coupon and payment frequency")
            if self.first_coupon_date and not self.issue_date < self.first_coupon_date <= self.maturity_date:
                raise InputError("first_coupon_date", "must be after issue and no later than maturity")
            if self.penultimate_coupon_date and not self.issue_date < self.penultimate_coupon_date < self.maturity_date:
                raise InputError("penultimate_coupon_date", "must be strictly between issue and maturity")
            if (self.first_coupon_date and self.penultimate_coupon_date
                    and self.first_coupon_date > self.penultimate_coupon_date):
                raise InputError("penultimate_coupon_date", "must not precede the first coupon")

    @classmethod
    def from_mapping(cls, data: object) -> "BondTerms":
        values = fields(data, {"bond_id", "currency", "kind", "face_value", "coupon_rate",
                               "issue_date", "maturity_date", "frequency", "day_count"},
                        {"redemption_factor", "business_day", "calendar_id", "end_of_month",
                         "first_coupon_date", "penultimate_coupon_date"}, "bond")
        return cls(**values)
