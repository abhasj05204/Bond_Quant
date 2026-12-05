import json
from pathlib import Path
import subprocess
import sys
import tempfile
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

    def test_custom_calendar_input(self):
        request = json.loads((SAMPLES / "fixed_rate.json").read_text())
        request["bond"]["calendar_id"] = "CUSTOM"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "request.json"
            path.write_text(json.dumps(request))
            calendar = Path(directory) / "calendar.json"
            calendar.write_text(json.dumps({"calendar_id": "CUSTOM", "holidays": ["2026-07-01"],
                                           "valid_from": "2026-01-01", "valid_through": "2032-01-01"}))
            command = [sys.executable, "-m", "bondquant", "cashflows", "--input", str(path),
                       "--calendar", str(calendar)]
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(result.stdout)["cashflows"][0]["payment_date"], "2026-07-02")
            calendar.write_text('{"calendar_id":"A","calendar_id":"B"}')
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stderr)["error"]["code"], "duplicate_field")
