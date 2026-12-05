from datetime import timedelta
from decimal import Decimal, localcontext
from random import Random
import unittest

from bondquant.market import ZeroCurve
from bondquant.precision import working_context
from tests.unit.test_zero_curve import snapshot


class CurveInvariants(unittest.TestCase):
    def test_discount_composition_and_context(self):
        curve = ZeroCurve(snapshot())
        random = Random(2026)
        start = curve.snapshot.as_of_date
        with working_context():
            for _ in range(100):
                offsets = sorted(random.sample(range(730), 3))
                a, b, c = [start + timedelta(days=n) for n in offsets]
                direct = curve.settlement_discount(a, c)
                chained = curve.settlement_discount(a, b) * curve.settlement_discount(b, c)
                self.assertLessEqual(abs(direct - chained), Decimal("1e-32"))
        expected = curve.discount(c)
        with localcontext() as ctx:
            ctx.prec = 3
            self.assertEqual(curve.discount(c), expected)
