from dataclasses import replace
from decimal import Decimal, localcontext
import unittest

from bondquant.domain.errors import InputError
from bondquant.elasticity.model import fit_demand
from tests.unit.test_demand_data import dataset

D = Decimal


class DemandModelTests(unittest.TestCase):
    def test_exact_inverse_demand(self):
        model = fit_demand(dataset())
        self.assertAlmostEqual(model.elasticity, D(-1), delta=D("1e-30"))
        self.assertAlmostEqual(model.predict(D(100)), D(100), delta=D("1e-28"))
        self.assertAlmostEqual(model.r_squared, D(1), delta=D("1e-30"))

    def test_constant_quantity(self):
        data = dataset()
        model = fit_demand(replace(data, observations=tuple(replace(r, quantity=D(100)) for r in data.observations)))
        self.assertAlmostEqual(model.elasticity, D(0), delta=D("1e-30"))
        self.assertIsNone(model.r_squared)

    def test_coverage(self):
        model = fit_demand(dataset())
        with self.assertRaises(InputError):
            model.predict(D(150))
        self.assertGreater(model.predict(D(150), extrapolate=True), 0)

    def test_context_isolation(self):
        expected = fit_demand(dataset()).as_dict()
        with localcontext() as ctx:
            ctx.prec = 3
            self.assertEqual(fit_demand(dataset()).as_dict(), expected)
