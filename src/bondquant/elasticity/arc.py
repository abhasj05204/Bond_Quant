from decimal import Decimal

from bondquant.domain.errors import InputError
from bondquant.precision import decimal_value, working_context


def arc_elasticity(price_a, quantity_a, price_b, quantity_b) -> Decimal:
    p1, q1, p2, q2 = (decimal_value(value, name) for value, name in
                      zip((price_a, quantity_a, price_b, quantity_b), ("p1", "q1", "p2", "q2")))
    if min(p1, p2) <= 0 or min(q1, q2) < 0 or (q1 == 0 and q2 == 0):
        raise InputError("arc", "positive prices and nonnegative quantities with positive sum required")
    if p1 == p2:
        raise InputError("arc", "prices must differ", "unidentifiable_elasticity")
    with working_context():
        return (q2 - q1) * (p1 + p2) / ((q1 + q2) * (p2 - p1))
