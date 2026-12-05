from datetime import date
from decimal import Decimal
import unittest

from bondquant.domain.market import MarketSnapshot
from bondquant.domain.request import PricingRequest
from bondquant.market import ZeroCurve
from bondquant.pricing.engine import price_bond
from tests.unit.test_market_request import REQUEST, MARKET

try:
    import QuantLib as ql
except ImportError:
    ql = None


def qdate(day):
    return ql.Date(day.day, day.month, day.year)


@unittest.skipIf(ql is None, "Install the pinned reference-only QuantLib package")
class CurveParity(unittest.TestCase):
    def test_linear_zero_curve(self):
        data = MARKET | {"rate_convention": {"compounding": "continuous"}}
        snapshot = MarketSnapshot.from_mapping(data)
        curve = ZeroCurve(snapshot)
        dates = [qdate(snapshot.as_of_date)] + [qdate(p.maturity_date) for p in snapshot.points]
        rates = [float(snapshot.points[0].zero_rate)] + [float(p.zero_rate) for p in snapshot.points]
        ref = ql.ZeroCurve(dates, rates, ql.Actual365Fixed())
        for day in (snapshot.as_of_date, date(2026, 6, 1), date(2028, 3, 1), snapshot.points[-1].maturity_date):
            self.assertAlmostEqual(float(curve.discount(day)), ref.discount(qdate(day)), delta=1e-13)
        req = PricingRequest.from_mapping(REQUEST | {"market": data})
        result = price_bond(req)
        expected = sum(float(row.flow.total) * ref.discount(qdate(row.flow.payment_date))
                       / ref.discount(qdate(req.settlement_date)) for row in result.discounted_flows)
        self.assertAlmostEqual(float(result.amounts.dirty_price), expected, delta=1e-8)
