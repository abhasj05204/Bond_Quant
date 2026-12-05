from decimal import Decimal
from dataclasses import replace
import unittest

from bondquant.domain.errors import InputError
from bondquant.elasticity.model import fit_demand
from bondquant.elasticity.scenarios import price_scenarios, bond_price_scenarios
from bondquant.pricing.engine import price_bond
from tests.unit.test_demand_data import dataset
from tests.unit.test_pricing import request


class DemandScenarioTests(unittest.TestCase):
    def test_price_shocks(self):
        output = price_scenarios(fit_demand(dataset()), Decimal(100), [-10, 0, 10, -100, 100])
        rows = output["scenarios"]
        self.assertGreater(Decimal(rows[0]["quantity_change_pct"]), 0)
        self.assertEqual(rows[1]["quantity_change_pct"], "0")
        self.assertLess(Decimal(rows[2]["quantity_change_pct"]), 0)
        self.assertIn("error", rows[3])
        self.assertIn("error", rows[4])

    def test_bond_integration(self):
        req = request(settlement="2026-03-03")
        data = replace(dataset(), bond_id=req.bond.bond_id)
        result = bond_price_scenarios(fit_demand(data), price_bond(req), [0])
        self.assertEqual(result["scenarios"][0]["quantity_change_pct"], "0")

    def test_future_observations(self):
        req = request()
        data = replace(dataset(), bond_id=req.bond.bond_id)
        with self.assertRaises(InputError):
            bond_price_scenarios(fit_demand(data), price_bond(req))
