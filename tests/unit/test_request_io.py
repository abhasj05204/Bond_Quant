import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from bondquant.domain.errors import InputError
from bondquant.domain.io import MAX_REQUEST_BYTES, load_request, request_summary

SAMPLES = Path(__file__).resolve().parents[2] / "data/samples"


class RequestIOTests(unittest.TestCase):
    def test_all_financial_samples(self):
        for name in ("fixed_rate.json", "zero_coupon.json", "irregular_coupon.json"):
            with self.subTest(name=name):
                path = SAMPLES / name
                request = load_request(path)
                expected = request_summary(request)
                result = subprocess.run([sys.executable, "-m", "bondquant", "validate", "--input", str(path)],
                                        capture_output=True, text=True, check=True)
                self.assertEqual(json.loads(result.stdout), expected)
                self.assertEqual(expected["status"], "validated")
                self.assertNotIn("price", expected)

    def test_json_numbers_are_parsed_exactly(self):
        raw = (SAMPLES / "fixed_rate.json").read_text().replace('"0.08"', '0.080000000000000001')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "request.json"
            path.write_text(raw)
            self.assertEqual(load_request(path).bond.coupon_rate, Decimal("0.080000000000000001"))

    def test_malformed_and_adversarial_json(self):
        cases = [(b'{"bond":1,"bond":2}', "duplicate_field"),
                 (b'{"value":NaN}', "invalid_input"),
                 (b'{"value":Infinity}', "invalid_input"),
                 (b'\xff', "invalid_json"),
                 (b'{"x":', "invalid_json"),
                 (b'[' * 2000 + b']' * 2000, "invalid_json"),
                 (b' ' * (MAX_REQUEST_BYTES + 1), "request_too_large")]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "request.json"
            for raw, code in cases:
                with self.subTest(code=code):
                    path.write_bytes(raw)
                    with self.assertRaises(InputError) as error:
                        load_request(path)
                    self.assertEqual(error.exception.code, code)

    def test_cli_returns_structured_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "request.json"
            path.write_text("{}")
            result = subprocess.run([sys.executable, "-m", "bondquant", "validate", "--input", str(path)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stderr)["error"]["code"], "missing_field")

    def test_depth_limit_does_not_count_quoted_brackets(self):
        sample = json.loads((SAMPLES / "fixed_rate.json").read_text())
        sample["note"] = "[" * 100 + '"quoted"' + "}" * 100
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "request.json"
            path.write_text(json.dumps(sample))
            with self.assertRaises(InputError) as error:
                load_request(path)
            self.assertEqual(error.exception.code, "unknown_field")
