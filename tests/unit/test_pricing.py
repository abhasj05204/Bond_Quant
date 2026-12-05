from decimal import Decimal, localcontext
import unittest

from bondquant.domain.request import PricingRequest
from bondquant.domain.errors import InputError
from bondquant.precision import working_context
from bondquant.pricing.engine import price_bond
from tests.unit.test_coupon_schedule import make_bond

D = Decimal


def request(rate="0.08", settlement="2026-01-01", **changes):
    return PricingRequest(make_bond(day_count="30E/360", **changes), settlement, settlement, yield_rate=rate)


class PricingTests(unittest.TestCase):
    def test_par_premium_discount(self):
        for rate, direction in (("0.08", 0), ("0.05", 1), ("0.10", -1)):
            price = price_bond(request(rate)).amounts.dirty_price
            if direction == 0:
                self.assertAlmostEqual(price, D(10000), delta=D("1e-27"))
            else:
                self.assertEqual(price > 10000, direction == 1)

    def test_zero_coupon_closed_form(self):
        result = price_bond(request("0.10", kind="zero_coupon", coupon_rate="0", frequency="none"))
        with working_context():
            self.assertEqual(result.amounts.dirty_price, D(10000) * (D("1.1") ** -5))
        self.assertEqual(result.amounts.accrued_interest, 0)

    def test_zero_yield_equals_remaining_total(self):
        result = price_bond(request("0", settlement="2026-04-01"))
        self.assertEqual(result.amounts.dirty_price, D(14000))
        self.assertEqual(result.amounts.accrued_interest, D(200))
        self.assertEqual(result.amounts.clean_price, D(13800))

    def test_breakdown_and_quote(self):
        result = price_bond(request(settlement="2026-04-01"))
        with working_context():
            self.assertEqual(sum(r.present_value for r in result.discounted_flows), result.amounts.dirty_price)
            self.assertEqual(result.amounts.clean_price + result.amounts.accrued_interest, result.amounts.dirty_price)
            self.assertEqual(D(result.as_dict()["dirty_per_100"]), result.amounts.dirty_price / 10000 * 100)

    def test_negative_yield(self):
        self.assertGreater(price_bond(request("-0.02")).amounts.dirty_price,
                           price_bond(request("0")).amounts.dirty_price)

    def test_context_isolation(self):
        expected = price_bond(request()).as_dict()
        with localcontext() as ctx:
            ctx.prec = 3
            self.assertEqual(price_bond(request()).as_dict(), expected)

    def test_market_mode_is_explicitly_rejected(self):
        from tests.unit.test_market_request import REQUEST, MARKET
        with self.assertRaises(InputError) as error:
            price_bond(PricingRequest.from_mapping(REQUEST | {"market": MARKET}))
        self.assertEqual(error.exception.code, "unsupported_mode")

    def test_adjusted_icma_partial_period(self):
        from datetime import date
        from bondquant.conventions import year_fraction
        from bondquant.cashflows import generate_cashflows
        from bondquant.pricing.timing import timed_flows
        bond = make_bond(issue_date="2024-02-29", maturity_date="2025-02-28",
                         day_count="ACT/ACT ICMA", business_day="preceding", end_of_month=True)
        schedule = generate_cashflows(bond)
        settlement = date(2024, 8, 29)
        timed = timed_flows(schedule, settlement)[0]
        self.assertEqual(timed.time, year_fraction(settlement, date(2024, 8, 30),
                                                 bond.day_count, schedule.periods[0].reference))
