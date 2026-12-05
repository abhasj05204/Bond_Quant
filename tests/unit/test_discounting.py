from decimal import Decimal, localcontext
import unittest

from bondquant.domain.errors import InputError
from bondquant.domain.market import RateConvention
from bondquant.precision import working_context
from bondquant.pricing.discounting import discount_factor

D = Decimal


class DiscountTests(unittest.TestCase):
    def test_periodic(self):
        annual = RateConvention()
        self.assertEqual(discount_factor(D("0.1"), D(2), annual),
                         D("0.8264462809917355371900826446280992"))
        semi = RateConvention(frequency="semiannual")
        with working_context():
            self.assertEqual(discount_factor(D("0.08"), D("0.5"), semi), 1 / D("1.04"))

    def test_simple_and_continuous(self):
        simple = RateConvention("simple", None)
        continuous = RateConvention("continuous", None)
        with working_context():
            self.assertEqual(discount_factor(D("0.05"), D(2), simple), 1 / D("1.1"))
            self.assertEqual(discount_factor(D("0.05"), D(2), continuous), D("-0.1").exp())

    def test_zero_and_negative_rates(self):
        for convention in (RateConvention(), RateConvention("simple", None), RateConvention("continuous", None)):
            self.assertEqual(discount_factor(D(0), D(5), convention), 1)
            self.assertEqual(discount_factor(D("0.08"), D(0), convention), 1)
            self.assertGreater(discount_factor(D("-0.02"), D(2), convention), 1)

    def test_invalid_domain_and_range(self):
        for rate, time, convention in ((D(-1), D(1), RateConvention()),
                                       (D("-0.5"), D(2), RateConvention("simple", None)),
                                       (D(1), D(-1), RateConvention()),
                                       (D(1), D("1e9"), RateConvention("continuous", None)),
                                       (D(-1), D("1e9"), RateConvention("continuous", None))):
            with self.subTest(rate=rate, time=time), self.assertRaises(InputError):
                discount_factor(rate, time, convention)

    def test_isolated_context(self):
        expected = discount_factor(D("0.03"), D("1.234"), RateConvention())
        with localcontext() as ctx:
            ctx.prec = 3
            self.assertEqual(discount_factor(D("0.03"), D("1.234"), RateConvention()), expected)
