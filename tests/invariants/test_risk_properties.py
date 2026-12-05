from dataclasses import replace
from decimal import Decimal
from random import Random
import unittest

from bondquant.precision import working_context
from bondquant.pricing.engine import price_bond
from bondquant.risk.analytics import analytical_risk
from bondquant.risk.scenarios import scenarios
from tests.unit.test_pricing import request


class RiskInvariants(unittest.TestCase):
    def test_scaling_and_convexity(self):
        rng = Random(2026)
        with working_context():
            for _ in range(40):
                req = request(str(Decimal(rng.randrange(-50, 300)) / 1000),
                              frequency=rng.choice(["annual", "semiannual", "quarterly", "monthly"]))
                risk = analytical_risk(price_bond(req))
                scaled = analytical_risk(price_bond(replace(req, bond=replace(req.bond, face_value=req.bond.face_value * 10))))
                self.assertAlmostEqual(risk.modified_duration, scaled.modified_duration, delta=Decimal("1e-30"))
                self.assertAlmostEqual(risk.dv01 * 10, scaled.dv01, delta=Decimal("1e-27"))
                rows = scenarios(req, [-100, 0, 100])["scenarios"]
                down, base, up = [Decimal(r["dirty_price"]) for r in rows]
                self.assertGreater(down + up, 2 * base)
