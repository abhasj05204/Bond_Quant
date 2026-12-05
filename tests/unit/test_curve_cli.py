import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]


class CurveCLI(unittest.TestCase):
    def test_snapshot_and_price(self):
        for command, path in (("curve", "data/market/synthetic_inr.json"),
                              ("price", "data/samples/fixed_rate_curve.json")):
            output = subprocess.run([sys.executable, "-m", "bondquant", command,
                                     "--input", str(ROOT / path)], capture_output=True, text=True, check=True)
            result = json.loads(output.stdout)
            self.assertTrue(result.get("points") or result.get("cashflows"))
