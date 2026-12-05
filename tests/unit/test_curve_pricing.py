from dataclasses import replace
from decimal import Decimal
import unittest

from bondquant.domain.request import PricingRequest
from bondquant.domain.market import MarketSnapshot
from bondquant.domain.errors import InputError
from bondquant.market import ZeroCurve
from bondquant.pricing.engine import price_bond
from bondquant.precision import working_context
from tests.unit.test_market_request import REQUEST, MARKET

D = Decimal


class CurvePricingTests(unittest.TestCase):
    def test_curve_valuation(self):
        req = PricingRequest.from_mapping(REQUEST | {"market": MARKET})
        result = price_bond(req)
        curve = ZeroCurve(req.market)
        with working_context():
            self.assertEqual(result.amounts.dirty_price, sum(
                row.flow.total * curve.settlement_discount(req.settlement_date, row.flow.payment_date)
                for row in result.discounted_flows))
        output = result.as_dict()
        self.assertEqual(output["pricing_mode"], "curve")
        self.assertEqual(output["market_snapshot_id"], req.market.snapshot_id)
        self.assertNotIn("yield_rate", output)

    def test_flat_continuous_spread_effect(self):
        market = MarketSnapshot.from_mapping(MARKET | {
            "rate_convention": {"compounding": "continuous"},
            "points": [{"maturity_date": "2040-01-01", "zero_rate": "0.05"}]})
        req = PricingRequest.from_mapping(REQUEST | {"market": MARKET})
        req = replace(req, market=market)
        low = price_bond(req).amounts.dirty_price
        high = price_bond(replace(req, credit_spread=D("0.01"))).amounts.dirty_price
        self.assertGreater(low, high)

    def test_coverage_policy(self):
        market = MarketSnapshot.from_mapping(MARKET | {
            "points": [{"maturity_date": "2027-01-01", "zero_rate": "0.05"}]})
        req = PricingRequest.from_mapping(REQUEST | {"market": MARKET})
        req = replace(req, market=market)
        with self.assertRaises(InputError) as error:
            price_bond(req)
        self.assertEqual(error.exception.code, "curve_coverage")
        self.assertGreater(price_bond(replace(req, market=replace(market, extrapolation="flat_zero"))).amounts.dirty_price, 0)
