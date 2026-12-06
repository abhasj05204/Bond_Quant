import copy
import json
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, localcontext, ROUND_UP
from pathlib import Path
import random
import unittest

from bondquant.batch import price_batch
from bondquant.domain.errors import InputError
from bondquant.domain.io import decode_json, load_json
from bondquant.domain.request import PricingRequest
from bondquant.pricing.engine import price_bond
from bondquant.pricing.yield_solver import solve_yield
from bondquant.precision import working_context

SAMPLES = Path(__file__).resolve().parents[2] / "data/samples"


class AdversarialTests(unittest.TestCase):
    def setUp(self):
        self.raw = load_json(SAMPLES / "fixed_rate.json")

    def test_strict_json_boundary(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}',
                    b'\xff', b'[' * 33 + b'0' + b']' * 33,
                    b'{"x":1e999999999999999999999999}', b'{"x":' + b'9'*5000 + b'}'):
            with self.subTest(raw=raw[:50]), self.assertRaises(InputError):
                decode_json(raw)
        self.assertEqual(decode_json(b'{"x":0.1234567890123456789012345678901234}')["x"],
                         Decimal("0.1234567890123456789012345678901234"))

    def test_invalid_financial_types(self):
        for field in ("face_value", "coupon_rate", "redemption_factor"):
            for value in (True, [], {}, "NaN", "1e999999", "0.00000000000000000001"):
                raw = copy.deepcopy(self.raw)
                raw["bond"][field] = value
                with self.subTest(field=field, value=value), self.assertRaises(InputError):
                    PricingRequest.from_mapping(raw)

    def test_seeded_yield_round_trips_and_monotonicity(self):
        rng = random.Random(20261206)
        for name in ("fixed_rate.json", "zero_coupon_yield.json", "irregular_coupon.json"):
            raw = load_json(SAMPLES / name)
            for _ in range(12):
                rate = Decimal(rng.randrange(-1000, 3000)) / 10000
                request = PricingRequest.from_mapping(dict(raw, yield_rate=str(rate)))
                result = price_bond(request)
                higher = price_bond(PricingRequest.from_mapping(dict(raw, yield_rate=str(rate + Decimal("0.001")))))
                with self.subTest(name=name, rate=rate), working_context():
                    self.assertGreater(result.amounts.dirty_price, higher.amounts.dirty_price)
                    solution = solve_yield(request, result.amounts.clean_price)
                    self.assertLess(abs(solution.yield_rate-rate), Decimal("1e-24"))
                    self.assertLess(abs(result.amounts.dirty_price-result.amounts.clean_price-result.amounts.accrued_interest),
                                    result.amounts.dirty_price*Decimal("1e-30"))

    def test_thread_context_isolation(self):
        request = PricingRequest.from_mapping(self.raw)
        expected = price_bond(request).as_dict()
        def worker(precision):
            with localcontext() as ctx:
                ctx.prec = precision
                ctx.rounding = ROUND_UP
                result = price_bond(request).as_dict()
                self.assertEqual(ctx.prec, precision)
                self.assertEqual(ctx.rounding, ROUND_UP)
                return result
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertTrue(all(r == expected for r in pool.map(worker, range(3, 35))))

    def test_malformed_rows_never_reorder_portfolio(self):
        rows = [self.raw, None, [], {}, {"bond": True}, self.raw] * 12
        baseline = price_batch(rows)
        self.assertEqual(baseline, price_batch(rows, workers=3))
        self.assertEqual(baseline["succeeded"], 24)
        self.assertEqual(baseline["failed"], 48)
        self.assertEqual([r["index"] for r in baseline["results"]], list(range(72)))
