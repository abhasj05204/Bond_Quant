from decimal import Decimal
import unittest

from bondquant.pricing.engine import price_bond
from bondquant.precision import working_context
from bondquant.risk import analytical_risk
from tests.unit.test_pricing import request


class AnalyticalRiskTests(unittest.TestCase):
    def test_zero_coupon_closed_form(self):
        result = price_bond(request("0.1", kind="zero_coupon", coupon_rate="0", frequency="none"))
        risk = analytical_risk(result)
        with working_context():
            self.assertEqual(risk.macaulay_duration, Decimal(5))
            self.assertEqual(risk.modified_duration, Decimal(5) / Decimal("1.1"))
            self.assertEqual(risk.convexity, Decimal(30) / Decimal("1.1")**2)
            self.assertEqual(risk.dv01, result.amounts.dirty_price * risk.modified_duration * Decimal("0.0001"))

    def test_coupon_duration_below_maturity(self):
        risk = analytical_risk(price_bond(request()))
        self.assertGreater(risk.macaulay_duration, 0)
        self.assertLess(risk.macaulay_duration, 5)
        self.assertGreater(risk.convexity, 0)
        self.assertGreater(risk.dv01, 0)
