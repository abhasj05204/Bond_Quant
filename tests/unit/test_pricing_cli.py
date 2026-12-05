import json
from pathlib import Path
import subprocess
import sys
import unittest
from decimal import Decimal

SAMPLES = Path(__file__).resolve().parents[2] / "data/samples"


class PricingCLI(unittest.TestCase):
    def run_cli(self, command, *args):
        return subprocess.run([sys.executable, "-m", "bondquant", command,
                               "--input", str(SAMPLES / "fixed_rate.json"), *args],
                              capture_output=True, text=True, check=True)

    def test_price_and_yield_roundtrip(self):
        price = json.loads(self.run_cli("price").stdout)
        result = json.loads(self.run_cli("yield", "--target-price", price["clean_price"]).stdout)
        self.assertAlmostEqual(Decimal(result["yield_rate"]), Decimal("0.1"), delta=Decimal("1e-24"))
        self.assertEqual(len(price["cashflows"]), 10)
