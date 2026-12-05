from enum import StrEnum


class BondKind(StrEnum):
    FIXED = "fixed_rate"
    ZERO = "zero_coupon"


class CouponFrequency(StrEnum):
    NONE = "none"
    ANNUAL = "annual"
    SEMIANNUAL = "semiannual"
    QUARTERLY = "quarterly"
    MONTHLY = "monthly"

    @property
    def payments_per_year(self) -> int:
        return {"none": 0, "annual": 1, "semiannual": 2, "quarterly": 4,
                "monthly": 12}[self.value]


class DayCount(StrEnum):
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    ACT_ACT_ISDA = "ACT/ACT ISDA"
    ACT_ACT_ICMA = "ACT/ACT ICMA"
    THIRTY_360_US = "30/360 US"
    THIRTY_E_360 = "30E/360"


class BusinessDay(StrEnum):
    UNADJUSTED = "unadjusted"
    FOLLOWING = "following"
    MODIFIED_FOLLOWING = "modified_following"
    PRECEDING = "preceding"
    MODIFIED_PRECEDING = "modified_preceding"


class Compounding(StrEnum):
    PERIODIC = "periodic"
    CONTINUOUS = "continuous"
    SIMPLE = "simple"
