import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bondquant.__main__ import smoke

SAMPLE = Path(__file__).resolve().parents[2] / "data/samples/engine.json"


class SmokeTests(unittest.TestCase):
    def test_sample(self):
        self.assertEqual(smoke(SAMPLE)["status"], "foundation-ready")

    def test_repeatability(self):
        self.assertEqual(smoke(SAMPLE), smoke(SAMPLE))

    def test_invalid_samples(self):
        cases = [[], {}, {"schema_version": 2}, {"schema_version": True},
                 {"schema_version": 1, "source": "real"},
                 {"schema_version": 1, "source": "synthetic", "valuation_date": "2026-02-30"},
                 {"schema_version": 1, "source": "synthetic", "valuation_date": "20260101"}]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.json"
            for case in cases:
                with self.subTest(case=case):
                    path.write_text(json.dumps(case), encoding="utf-8")
                    with self.assertRaises((ValueError, KeyError)):
                        smoke(path)

    def test_cli_output(self):
        result = subprocess.run([sys.executable, "-m", "bondquant", "smoke", "--input", str(SAMPLE)],
                                capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout), smoke(SAMPLE))

    def test_cli_missing_file(self):
        result = subprocess.run([sys.executable, "-m", "bondquant", "smoke", "--input", str(SAMPLE.parent / "missing.json")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Invalid sample", result.stderr)
