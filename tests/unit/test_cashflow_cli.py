import json
from pathlib import Path
import subprocess
import sys
import unittest

from bondquant.cashflows import generate_cashflows
from bondquant.domain.io import load_request

SAMPLES = Path(__file__).resolve().parents[2] / "data/samples"


class CashFlowCLITests(unittest.TestCase):
    def test_samples(self):
        for name in ("fixed_rate", "zero_coupon", "irregular_coupon"):
            path = SAMPLES / (name + ".json")
            request = load_request(path)
            output = subprocess.run([sys.executable, "-m", "bondquant", "cashflows", "--input", str(path)],
                                    capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(output.stdout),
                             generate_cashflows(request.bond).as_dict(request.settlement_date))
