from decimal import Decimal
import unittest

from bondquant.domain.request import PricingRequest
from bondquant.risk.scenarios import scenarios, shifted_request
from tests.unit.test_pricing import request
from tests.unit.test_market_request import REQUEST, MARKET


class ScenarioTests(unittest.TestCase):
    def test_order_and_zero_shock(self):
        req = request()
        output = scenarios(req, [100, 0, -100])
        rows = output["scenarios"]
        self.assertEqual([r["shock_bps"] for r in rows], ["100", "0", "-100"])
        self.assertLess(Decimal(rows[0]["price_change"]), 0)
        self.assertEqual(rows[1]["price_change"], "0")
        self.assertGreater(Decimal(rows[2]["price_change"]), 0)
        self.assertEqual(req.yield_rate, Decimal("0.08"))

    def test_invalid_scenario_isolated(self):
        output = scenarios(request("-0.95", frequency="annual"), [-10000, 0])
        self.assertIn("error", output["scenarios"][0])
        self.assertEqual(output["scenarios"][1]["price_change"], "0")

    def test_curve_shift_and_spread(self):
        req = PricingRequest.from_mapping(REQUEST | {"market": MARKET})
        shifted = shifted_request(req, 25)
        self.assertEqual(shifted.market.points[0].zero_rate - req.market.points[0].zero_rate,
                         Decimal("0.0025"))
        self.assertEqual(shifted.credit_spread, req.credit_spread)
        spread = shifted_request(req, 25, "spread")
        self.assertEqual(spread.market, req.market)
        self.assertEqual(spread.credit_spread, Decimal("0.0025"))

    def test_invalid_axis_rejected_before_repricing(self):
        from bondquant.domain.errors import InputError
        for axis in ("unknown", "spread"):
            with self.assertRaises(InputError):
                scenarios(request(), [0], axis=axis)
