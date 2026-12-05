from dataclasses import FrozenInstanceError, replace
from decimal import Decimal, localcontext
import unittest

from bondquant.domain.bond import BondTerms
from bondquant.domain.conventions import CouponFrequency
from bondquant.domain.errors import InputError
from bondquant.domain.market import MarketSnapshot, RateConvention
from bondquant.domain.request import PricingRequest
from bondquant.domain.result import PriceAmounts
from tests.unit.test_bond_terms import FIXED

MARKET = {"snapshot_id": "SYN-1", "as_of_date": "2026-03-01", "currency": "INR",
          "source": "synthetic", "points": [{"maturity_date": "2027-03-01", "zero_rate": "-0.01"},
                                            {"maturity_date": "2032-03-01", "zero_rate": "0.075"}]}
REQUEST = {"bond": FIXED, "valuation_date": "2026-03-01", "settlement_date": "2026-03-03"}


class MarketTests(unittest.TestCase):
    def test_snapshot_immutable(self):
        snapshot = MarketSnapshot.from_mapping(MARKET)
        self.assertEqual(snapshot.points[0].zero_rate, Decimal("-0.01"))
        self.assertIsInstance(snapshot.points, tuple)
        with self.assertRaises(FrozenInstanceError):
            snapshot.points = ()

    def test_invalid_curve_points(self):
        points = MARKET["points"]
        for invalid in ([], [points[1], points[0]], [points[0], points[0]],
                        [{"maturity_date": MARKET["as_of_date"], "zero_rate": 0}],
                        [{"maturity_date": "2030-01-01", "zero_rate": "-1"}],
                        [{"maturity_date": "2030-01-01", "zero_rate": "NaN"}],
                        [{"maturity_date": "2030-01-01", "zero_rate": 0.05}]):
            with self.subTest(points=invalid), self.assertRaises(InputError):
                MarketSnapshot.from_mapping(MARKET | {"points": invalid})

    def test_rate_conventions(self):
        continuous = RateConvention.from_mapping({"compounding": "continuous"})
        self.assertIsNone(continuous.frequency)
        self.assertEqual(continuous.validate_rate("-1", "rate"), Decimal("-1"))
        for data in ({"compounding": "continuous", "frequency": "annual"},
                     {"compounding": "periodic", "frequency": "none"}):
            with self.assertRaises(InputError):
                RateConvention.from_mapping(data)

    def test_invalid_market_metadata(self):
        for change in ({"day_count": "ACT/ACT ICMA"}, {"currency": "inr"}, {"source": "live"}):
            with self.subTest(change=change), self.assertRaises(InputError):
                MarketSnapshot.from_mapping(MARKET | change)


class PricingRequestTests(unittest.TestCase):
    def test_yield_mode(self):
        request = PricingRequest.from_mapping(REQUEST | {"yield_rate": "-0.02"})
        self.assertEqual(request.yield_frequency, CouponFrequency.SEMIANNUAL)
        self.assertEqual(request.yield_rate, Decimal("-0.02"))

    def test_curve_mode(self):
        request = PricingRequest.from_mapping(REQUEST | {"market": MARKET, "credit_spread": "0.015"})
        self.assertIsNone(request.yield_rate)
        self.assertEqual(request.credit_spread, Decimal("0.015"))

    def test_zero_coupon_default_yield_frequency(self):
        bond = FIXED | {"kind": "zero_coupon", "coupon_rate": 0, "frequency": "none"}
        request = PricingRequest.from_mapping(REQUEST | {"bond": bond, "yield_rate": 0})
        self.assertEqual(request.yield_frequency, CouponFrequency.ANNUAL)

    def test_invalid_requests(self):
        invalid = ({}, {"market": MARKET, "yield_rate": "0.05"},
                   {"yield_rate": "-2"}, {"yield_rate": "0.05", "yield_frequency": "none"},
                   {"yield_rate": "0.05", "credit_spread": "0.01"},
                   {"market": MARKET, "yield_frequency": "annual"},
                   {"market": MARKET, "credit_spread": "-0.99"},
                   {"market": MARKET | {"currency": "USD"}},
                   {"market": MARKET | {"as_of_date": "2026-03-02"}},
                   {"yield_rate": 0, "settlement_date": FIXED["maturity_date"]},
                   {"yield_rate": 0, "settlement_date": "2026-02-28"},
                   {"yield_rate": 0, "valuation_date": "2025-12-31"})
        for change in invalid:
            with self.subTest(change=change), self.assertRaises(InputError):
                PricingRequest.from_mapping(REQUEST | change)

    def test_amount_identity_and_context(self):
        amounts = PriceAmounts(Decimal("9700.123456"), Decimal("200.123456"))
        with localcontext() as ctx:
            ctx.prec = 3
            self.assertEqual(amounts.as_dict(), {"dirty_price": "9700.123456",
                                                "accrued_interest": "200.123456",
                                                "clean_price": "9500"})
        with self.assertRaises(InputError):
            PriceAmounts(0.1, Decimal(0))
        with self.assertRaises(InputError):
            PriceAmounts(Decimal(0), Decimal(0))

    def test_out_of_range_price_components(self):
        for dirty, accrued in ((Decimal("1e1000"), Decimal(0)), (Decimal(100), Decimal("-1")),
                               (Decimal("1" * 35), Decimal(0))):
            with self.subTest(dirty=dirty, accrued=accrued), self.assertRaises(InputError):
                PriceAmounts(dirty, accrued)
