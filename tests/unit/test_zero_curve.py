from datetime import date
from decimal import Decimal
import unittest

from bondquant.domain.market import MarketSnapshot
from bondquant.domain.errors import InputError
from bondquant.market import ZeroCurve
from bondquant.precision import working_context

D = Decimal


def snapshot(**changes):
    return MarketSnapshot.from_mapping({
        "snapshot_id": "TEST", "as_of_date": "2023-01-01", "currency": "INR",
        "points": [{"maturity_date": "2024-01-01", "zero_rate": "0.04"},
                   {"maturity_date": "2024-12-31", "zero_rate": "0.06"}],
        "rate_convention": {"compounding": "continuous"}, **changes})


class CurveTests(unittest.TestCase):
    def test_nodes_and_midpoint(self):
        curve = ZeroCurve(snapshot())
        self.assertEqual(curve.zero_rate("2024-01-01"), D("0.04"))
        self.assertEqual(curve.zero_rate("2024-12-31"), D("0.06"))
        with working_context():
            self.assertAlmostEqual(curve.zero_rate("2024-07-01"), D("0.04") + D("0.02") * 182 / 365,
                                   delta=D("1e-33"))
        self.assertEqual(curve.discount("2023-01-01"), 1)

    def test_short_end_and_extrapolation(self):
        curve = ZeroCurve(snapshot())
        self.assertEqual(curve.zero_rate("2023-02-01"), D("0.04"))
        with self.assertRaises(InputError):
            curve.discount("2025-01-01")
        self.assertEqual(ZeroCurve(snapshot(), "flat_zero").zero_rate("2025-01-01"), D("0.06"))

    def test_normalization_and_spread(self):
        curve = ZeroCurve(snapshot(), spread=D("0.01"))
        with working_context():
            self.assertEqual(curve.discount("2024-01-01"), D("-0.05").exp())
            self.assertEqual(curve.settlement_discount("2024-01-01", "2024-12-31"),
                             curve.discount("2024-12-31") / curve.discount("2024-01-01"))
        self.assertEqual(curve.settlement_discount("2024-01-01", "2024-01-01"), 1)

    def test_invalid_queries(self):
        curve = ZeroCurve(snapshot())
        for day in ("2022-12-31", "2025-01-01"):
            with self.assertRaises(InputError):
                curve.discount(day)
        with self.assertRaises(InputError):
            curve.settlement_discount("2024-02-01", "2024-01-01")
        with self.assertRaises(InputError):
            ZeroCurve(snapshot(), "unknown")

    def test_single_node_and_negative_rate(self):
        curve = ZeroCurve(snapshot(points=[{"maturity_date": "2024-01-01", "zero_rate": "-0.01"}]))
        self.assertGreater(curve.discount("2024-01-01"), 1)

    def test_duplicate_day_count_tenors(self):
        with self.assertRaises(InputError):
            ZeroCurve(snapshot(day_count="30E/360", points=[
                {"maturity_date": "2024-01-30", "zero_rate": "0.04"},
                {"maturity_date": "2024-01-31", "zero_rate": "0.05"}]))

    def test_simple_compounding_invalid_node_or_extrapolation(self):
        data = snapshot(rate_convention={"compounding": "simple"},
                        points=[{"maturity_date": "2024-01-01", "zero_rate": "-0.5"}])
        curve = ZeroCurve(data, "flat_zero")
        with self.assertRaises(InputError):
            curve.discount("2026-01-01")
        with self.assertRaises(InputError):
            ZeroCurve(data, spread=D("-0.6"))
