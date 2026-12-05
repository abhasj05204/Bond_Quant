from dataclasses import replace
from decimal import Decimal
from random import Random
from statistics import linear_regression
import math
import unittest

from bondquant.elasticity.data import Observation
from bondquant.elasticity.model import fit_demand
from bondquant.elasticity.arc import arc_elasticity
from bondquant.precision import working_context
from tests.unit.test_demand_data import dataset


class DemandInvariants(unittest.TestCase):
    def test_independent_regression_reference(self):
        rng = Random(2026)
        from datetime import date, timedelta
        for _ in range(30):
            rows = tuple(Observation(date(2026, 1, 1) + timedelta(days=i),
                                     str(rng.randrange(50, 150)), str(rng.randrange(100, 1000)))
                         for i in range(12))
            data = replace(dataset(), observations=rows)
            result = fit_demand(data)
            ref = linear_regression([math.log(float(r.price)) for r in rows],
                                    [math.log(float(r.quantity)) for r in rows])
            self.assertAlmostEqual(float(result.elasticity), ref.slope, delta=1e-12)

    def test_unit_scaling(self):
        data = dataset()
        with working_context():
            original = fit_demand(data)
            scaled = fit_demand(replace(data, observations=tuple(
                replace(r, price=r.price*10, quantity=r.quantity*100) for r in data.observations)))
            self.assertAlmostEqual(original.elasticity, scaled.elasticity, delta=Decimal("1e-29"))
            self.assertAlmostEqual(original.predict(Decimal(100))*100,
                                   scaled.predict(Decimal(1000)), delta=Decimal("1e-25"))

    def test_arc_direction_and_scale(self):
        self.assertEqual(arc_elasticity(80, 125, 100, 100), arc_elasticity(1000, 1000, 800, 1250))
