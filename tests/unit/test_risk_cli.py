import json
from pathlib import Path
import subprocess
import sys
import unittest

SAMPLE = Path(__file__).resolve().parents[2] / "data/samples/fixed_rate.json"


class RiskCLI(unittest.TestCase):
    def test_risk_and_scenarios(self):
        for command, key in (("risk", "effective_duration"), ("scenarios", "scenarios")):
            output = subprocess.run([sys.executable, "-m", "bondquant", command,
                                     "--input", str(SAMPLE)], capture_output=True, text=True, check=True)
            self.assertIn(key, json.loads(output.stdout))
