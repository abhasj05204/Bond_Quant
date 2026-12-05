from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, DefaultContext, Inexact, ROUND_DOWN, localcontext
import unittest

from bondquant.domain.errors import InputError
from bondquant.precision import decimal_text, decimal_value, round_amount, working_context


class PrecisionTests(unittest.TestCase):
    def test_exact_input(self):
        self.assertEqual(decimal_value("0.1", "rate") + decimal_value("0.2", "rate"), Decimal("0.3"))
        self.assertEqual(decimal_value(100, "face"), Decimal(100))
        self.assertEqual(decimal_value("1.234567890123456789012345678901234", "face"),
                         Decimal("1.234567890123456789012345678901234"))

    def test_reject_unsafe_input(self):
        for value in (0.1, True, None, "NaN", Decimal("Infinity"), "1_000", " 12",
                      "1e1000", "1e-1000", Decimal("0E+999999"), "1." + "2" * 34, 10**100):
            with self.subTest(value=value), self.assertRaises(InputError):
                decimal_value(value, "amount")

    def test_canonical_text(self):
        for value, expected in (("100.00", "100"), ("-0.00", "0"), ("1.2300", "1.23"), ("1e3", "1000")):
            self.assertEqual(decimal_text(Decimal(value)), expected)

    def test_half_even_at_output_boundary(self):
        self.assertEqual(round_amount(Decimal("1.005")), Decimal("1.00"))
        self.assertEqual(round_amount(Decimal("1.015")), Decimal("1.02"))
        self.assertEqual(round_amount(Decimal("-1.015")), Decimal("-1.02"))
        self.assertEqual(round_amount(Decimal("1234567890123456789012345"), 8),
                         Decimal("1234567890123456789012345.00000000"))

    def test_context_isolated_from_caller(self):
        with localcontext() as outside:
            outside.prec = 3
            outside.rounding = ROUND_DOWN
            with working_context() as ctx:
                self.assertEqual(ctx.prec, 34)
                self.assertEqual(Decimal(1) / Decimal(3), Decimal("0." + "3" * 34))
            self.assertEqual(outside.prec, 3)
            self.assertEqual(outside.rounding, ROUND_DOWN)
            self.assertEqual(round_amount(Decimal("1.015")), Decimal("1.02"))

    def test_thread_repeatability(self):
        def calculate(_):
            with working_context():
                return decimal_text(Decimal(1) / Decimal(7))
        with ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(calculate, range(64)))
        self.assertEqual(len(set(results)), 1)

    def test_context_does_not_inherit_default_traps(self):
        previous = DefaultContext.traps[Inexact]
        try:
            DefaultContext.traps[Inexact] = True
            with working_context() as ctx:
                self.assertFalse(ctx.traps[Inexact])
                self.assertEqual(Decimal(1) / Decimal(3), Decimal("0." + "3" * 34))
        finally:
            DefaultContext.traps[Inexact] = previous

    def test_decimal_serialization_is_bounded(self):
        with self.assertRaises(InputError):
            decimal_text(Decimal("1e1000000"))
