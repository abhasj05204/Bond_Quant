from decimal import Decimal, DecimalException

from bondquant.domain.conventions import Compounding
from bondquant.domain.errors import InputError
from bondquant.domain.market import RateConvention
from bondquant.precision import working_context, working_decimal


def discount_factor(rate: Decimal, time: Decimal, convention: RateConvention) -> Decimal:
    rate = working_decimal(rate, "rate")
    time = working_decimal(time, "time")
    if time < 0:
        raise InputError("time", "discount horizon cannot be negative")
    if not isinstance(convention, RateConvention):
        raise InputError("rate_convention", "expected RateConvention")
    with working_context():
        try:
            if convention.compounding == Compounding.PERIODIC:
                m = Decimal(convention.frequency.payments_per_year)
                base = 1 + rate / m
                if base <= 0:
                    raise InputError("rate", "periodic discount base must be positive")
                factor = base ** (-m * time)
            elif convention.compounding == Compounding.SIMPLE:
                base = 1 + rate * time
                if base <= 0:
                    raise InputError("rate", "simple discount denominator must be positive")
                factor = 1 / base
            else:
                factor = (-rate * time).exp()
        except DecimalException:
            raise InputError("discount_factor", "discount factor exceeds numerical range",
                             "numerical_range") from None
        if not factor.is_finite() or factor <= 0:
            raise InputError("discount_factor", "discount factor exceeds numerical range",
                             "numerical_range")
        return factor
