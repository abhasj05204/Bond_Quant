from decimal import Decimal
import unittest

from bondquant.elasticity.arc import arc_elasticity
from bondquant.domain.errors import InputError


class ArcTests(unittest.TestCase):
    def test_midpoint_symmetry(self):
        self.assertEqual(arc_elasticity(80, 125, 100, 100), Decimal(-1))
        self.assertEqual(arc_elasticity(100, 100, 80, 125), Decimal(-1))

    def test_zero_quantity_endpoint(self):
        self.assertEqual(arc_elasticity(100, 100, 300, 0), Decimal(-4))

    def test_invalid(self):
        for args in ((1, 1, 1, 2), (1, 0, 2, 0), (0, 1, 2, 1)):
            with self.assertRaises(InputError):
                arc_elasticity(*args)
