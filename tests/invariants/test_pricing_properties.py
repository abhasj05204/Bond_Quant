from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from random import Random
import unittest

from bondquant.pricing.engine import price_bond
from bondquant.pricing.yield_solver import solve_yield
from bondquant.precision import working_context
from tests.unit.test_pricing import request


class PriceInvariants(unittest.TestCase):
    def test_monotonicity_and_scaling(self):
        rng = Random(2026)
        with working_context():
            for _ in range(60):
                rate = Decimal(rng.randrange(-50, 500)) / 1000
                req = request(str(rate), settlement="2026-03-03",
                              frequency=rng.choice(["annual", "semiannual", "quarterly", "monthly"]))
                price = price_bond(req).amounts
                higher = price_bond(replace(req, yield_rate=rate + Decimal("0.001"))).amounts
                self.assertGreater(price.dirty_price, higher.dirty_price)
                scaled = price_bond(replace(req, bond=replace(req.bond, face_value=req.bond.face_value * 10))).amounts
                self.assertLessEqual(abs(scaled.dirty_price - price.dirty_price * 10), Decimal("1e-25"))
                self.assertLessEqual(abs(price.clean_price + price.accrued_interest - price.dirty_price),
                                     Decimal("1e-27"))

    def test_concurrent_repeatability(self):
        req = request("0.075", settlement="2026-03-03")
        expected = price_bond(req).as_dict()
        with ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(lambda _: price_bond(req).as_dict(), range(32)))
        self.assertTrue(all(result == expected for result in results))
