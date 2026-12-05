from decimal import Decimal, localcontext
import unittest

from bondquant.domain.errors import InputError
from bondquant.domain.request import PricingRequest
from bondquant.risk.numerical import analyze_risk
from tests.unit.test_pricing import request
from tests.unit.test_market_request import REQUEST, MARKET

D = Decimal


class NumericalRiskTests(unittest.TestCase):
    def test_derivative_convergence(self):
        for rate in ("-0.02", "0", "0.08"):
            result = analyze_risk(request(rate), "0.01")
            exact = result["analytical"]
            self.assertAlmostEqual(D(result["effective_duration"]), D(exact["modified_duration"]), delta=D("1e-9"))
            self.assertAlmostEqual(D(result["effective_convexity"]), D(exact["convexity"]), delta=D("1e-8"))
            self.assertGreater(D(result["dv01"]), 0)
            self.assertGreater(D(result["pv01"]), 0)

    def test_curve_rate_and_spread(self):
        req = PricingRequest.from_mapping(REQUEST | {"market": MARKET})
        rate = analyze_risk(req)
        spread = analyze_risk(req, axis="spread")
        self.assertIsNone(rate["analytical"])
        self.assertAlmostEqual(D(rate["effective_duration"]), D(spread["effective_duration"]), delta=D("1e-24"))

    def test_invalid_bump(self):
        for value in (0, -1, 101, "NaN", 0.1):
            with self.assertRaises(InputError):
                analyze_risk(request(), value)
        with self.assertRaises(InputError):
            analyze_risk(request(), axis="spread")

    def test_context_isolation(self):
        expected = analyze_risk(request())
        with localcontext() as ctx:
            ctx.prec = 3
            self.assertEqual(analyze_risk(request()), expected)

    def test_zero_coupon_numerical_sensitivity(self):
        result = analyze_risk(request("0.1", kind="zero_coupon", coupon_rate="0", frequency="none"), "0.01")
        self.assertAlmostEqual(D(result["effective_duration"]), D(result["analytical"]["modified_duration"]),
                               delta=D("1e-9"))
