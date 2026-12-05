from decimal import Decimal
import unittest

from bondquant.domain.errors import InputError
from bondquant.precision import working_context
from bondquant.pricing.engine import price_bond
from bondquant.pricing.yield_solver import solve_yield
from tests.unit.test_pricing import request

D = Decimal


class YieldSolverTests(unittest.TestCase):
    def test_round_trip(self):
        for rate in ("-0.1", "0", "0.025", "0.08", "0.25", "2"):
            with self.subTest(rate=rate), working_context():
                req = request(rate, settlement="2026-04-01")
                price = price_bond(req).amounts
                for clean in (True, False):
                    target = price.clean_price if clean else price.dirty_price
                    result = solve_yield(req, target, clean=clean)
                    self.assertLessEqual(abs(result.yield_rate - D(rate)), D("1e-24"))
                    self.assertLessEqual(abs(result.residual), price.dirty_price * D("1e-25"))

    def test_zero_coupon(self):
        req = request("0.12", kind="zero_coupon", coupon_rate="0", frequency="none")
        result = solve_yield(req, price_bond(req).amounts.dirty_price, clean=False)
        self.assertAlmostEqual(result.yield_rate, D("0.12"), delta=D("1e-24"))

    def test_unbracketed_and_invalid_price(self):
        req = request()
        for target in ("0", "-1", "NaN", "0.000000000000000001"):
            with self.subTest(target=target), self.assertRaises(InputError):
                solve_yield(req, target, clean=False)

    def test_negative_clean_price_permitted(self):
        req = request("10", settlement="2026-06-30", coupon_rate="0.08")
        price = price_bond(req).amounts
        result = solve_yield(req, price.clean_price)
        self.assertAlmostEqual(result.yield_rate, D(10), delta=D("1e-24"))

    def test_roundtrip_large_notional(self):
        req = request("0.04", face_value="1e24", redemption_factor="100")
        price = price_bond(req).amounts.dirty_price
        result = solve_yield(req, price, clean=False)
        self.assertAlmostEqual(result.yield_rate, D("0.04"), delta=D("1e-24"))
        from bondquant.precision import decimal_text
        result = solve_yield(req, decimal_text(price), clean=False)
        self.assertAlmostEqual(result.yield_rate, D("0.04"), delta=D("1e-24"))
