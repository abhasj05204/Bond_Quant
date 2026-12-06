import json
from decimal import localcontext
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bondquant.batch import price_batch
from bondquant.domain.request import PricingRequest
from bondquant.calendars import HolidayCalendar
from bondquant.domain.errors import InputError
from bondquant.domain.io import load_json, load_request
from bondquant.pricing.engine import price_bond

SAMPLES = Path(__file__).resolve().parents[2] / "data/samples"


class BatchPricingTests(unittest.TestCase):
    def setUp(self):
        self.requests = [load_json(SAMPLES / name) for name in
                         ("fixed_rate.json", "zero_coupon.json", "irregular_coupon.json",
                          "fixed_rate_curve.json", "zero_coupon_yield.json")]

    def test_single_price_parity(self):
        result = price_batch(self.requests, include_cashflows=True)
        self.assertEqual(result["succeeded"], 5)
        for raw, row in zip(self.requests, result["results"]):
            self.assertEqual(row["result"], price_bond(PricingRequest.from_mapping(raw)).as_dict())

    def test_parallel_order_errors_and_duplicates(self):
        requests = [self.requests[i % 5] for i in range(260)]
        requests[17] = {}
        requests[129] = dict(self.requests[0], settlement_date="invalid")
        expected = price_batch(requests)
        with localcontext() as ctx:
            ctx.prec = 6
            self.assertEqual(price_batch(requests, workers=2), expected)
            self.assertEqual(price_batch(requests), expected)
        self.assertEqual(expected["failed"], 2)
        self.assertEqual([r["index"] for r in expected["results"]], list(range(260)))
        self.assertEqual(expected["results"][0]["result"], expected["results"][5]["result"])
        self.assertNotIn("cashflows", expected["results"][0]["result"])

    def test_invalid_configuration(self):
        for workers in (0, 33, True, 1.5):
            with self.assertRaises(InputError):
                price_batch(self.requests, workers=workers)
        for requests in ([], {}, [None] * 100001):
            with self.assertRaises(InputError):
                price_batch(requests)
        with self.assertRaises(InputError):
            price_batch(self.requests, include_cashflows=1)

    def test_shared_calendar_and_typed_parallel_requests(self):
        requests = [load_request(SAMPLES / "fixed_rate.json"),
                    load_request(SAMPLES / "zero_coupon.json")]
        calendars = (HolidayCalendar("CUSTOM"),)
        self.assertEqual(price_batch(requests, calendars=calendars, workers=2),
                         price_batch(requests, calendars=calendars))
        with self.assertRaises(InputError):
            price_batch(requests, calendars=calendars * 2)

    def test_typed_request(self):
        request = load_request(SAMPLES / "fixed_rate.json")
        self.assertEqual(price_batch([request], workers=2)["succeeded"], 1)

    def test_cli_parallel(self):
        raw = json.loads((SAMPLES / "fixed_rate.json").read_text())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "batch.json"
            path.write_text(json.dumps([raw, {}, raw]))
            cmd = [sys.executable, "-m", "bondquant", "batch", "--input", str(path)]
            single = subprocess.run(cmd, check=True, capture_output=True, text=True)
            parallel = subprocess.run(cmd + ["--workers", "2"], check=True,
                                      capture_output=True, text=True)
            self.assertEqual(single.stdout, parallel.stdout)
            self.assertEqual(json.loads(parallel.stdout)["failed"], 1)

    def test_summary_serialization_parity(self):
        for raw in self.requests:
            result = price_bond(PricingRequest.from_mapping(raw))
            expected = result.as_dict()
            expected.pop("cashflows")
            self.assertEqual(result.as_dict(include_cashflows=False), expected)

    def test_chunked_calendar_detail_parity(self):
        from datetime import date
        calendar = HolidayCalendar("CUSTOM", holidays={date(2026, 7, 1)})
        rows = [dict(raw, bond=dict(raw["bond"], calendar_id="CUSTOM"))
                for raw in self.requests[:1]] * 65
        rows[32] = {}
        expected = price_batch(rows, calendars=(calendar,), include_cashflows=True)
        self.assertEqual(expected["succeeded"], 64)
        self.assertEqual(price_batch(rows, calendars=(calendar,), workers=3,
                                     include_cashflows=True), expected)
