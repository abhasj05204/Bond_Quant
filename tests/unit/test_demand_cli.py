import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]


class DemandCLI(unittest.TestCase):
    def test_bond_demand(self):
        output = subprocess.run([sys.executable, "-m", "bondquant", "demand",
                                 "--input", str(ROOT / "data/samples/demand.json"),
                                 "--bond-request", str(ROOT / "data/samples/fixed_rate.json")],
                                capture_output=True, text=True, check=True)
        result = json.loads(output.stdout)
        self.assertEqual(result["model"]["source"], "synthetic")
        self.assertEqual(len(result["scenarios"]), 5)
        self.assertIn("endpoint_arc_elasticity", result)
