import importlib.util
import json
from pathlib import Path
import unittest

from bondquant.domain.io import load_request
from bondquant.pricing.engine import price_bond

SAMPLES = Path(__file__).resolve().parents[2] / "data/samples"
HAS_API = importlib.util.find_spec("fastapi") is not None


@unittest.skipUnless(HAS_API, "install requirements-api-test.txt for HTTP checks")
class APITests(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from bondquant.api import app
        self.client = TestClient(app)
        self.request = json.loads((SAMPLES / "fixed_rate.json").read_text())

    def test_price_matches_core(self):
        response = self.client.post("/v1/price", json={"request": self.request})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), price_bond(load_request(SAMPLES / "fixed_rate.json")).as_dict())

    def test_valuation_endpoints(self):
        price = self.client.post("/v1/price", json={"request": self.request}).json()
        for endpoint, extra in [
            ("validate", {}), ("cashflows", {}), ("risk", {}),
            ("scenarios", {"shocks": [-10, 0, 10]}),
            ("yield", {"target_price": price["clean_price"]}),
        ]:
            with self.subTest(endpoint=endpoint):
                response = self.client.post("/v1/" + endpoint, json={"request": self.request, **extra})
                self.assertEqual(response.status_code, 200, response.text)

    def test_curve_and_demand(self):
        market = json.loads((SAMPLES.parent / "market/synthetic_inr.json").read_text())
        dataset = json.loads((SAMPLES / "demand.json").read_text())
        self.assertEqual(self.client.post("/v1/curve", json={"market": market}).status_code, 200)
        response = self.client.post("/v1/demand", json={"dataset": dataset, "request": self.request})
        self.assertEqual(response.status_code, 200, response.text)

    def test_batch_parity_and_row_errors(self):
        payload = {"requests": [self.request, {}, self.request]}
        sequential = self.client.post("/v1/batch", json=payload)
        parallel = self.client.post("/v1/batch", json={**payload, "workers": 2})
        self.assertEqual(sequential.status_code, 200)
        self.assertEqual(parallel.status_code, 200)
        self.assertEqual(sequential.json(), parallel.json())
        self.assertEqual(parallel.json()["failed"], 1)

    def test_exact_json_and_errors(self):
        body = json.dumps({"request": self.request}).replace('"0.08"', '0.080000000000000001')
        response = self.client.post("/v1/validate", content=body,
                                    headers={"Content-Type": "application/json"})
        self.assertEqual(response.json()["coupon_rate"], "0.080000000000000001")
        for raw, status in [('{"request":1,"request":2}', 400), ('{', 400),
                            ('{}', 422), (' ' * (2 * 1024 * 1024 + 1), 413)]:
            response = self.client.post("/v1/price", content=raw,
                                        headers={"Content-Type": "application/json"})
            self.assertEqual(response.status_code, status)
            self.assertIn("error", response.json())
        self.assertEqual(self.client.post("/v1/price", content="{}").status_code, 415)

    def test_health_schema_and_cors(self):
        self.assertEqual(self.client.get("/health").json()["status"], "ok")
        schema = self.client.get("/openapi.json").json()
        self.assertIn("requestBody", schema["paths"]["/v1/price"]["post"])
        response = self.client.options("/v1/price", headers={
            "Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"})
        self.assertEqual(response.headers["access-control-allow-origin"], "http://localhost:3000")

    def test_http_batch_limits(self):
        for payload in ({"requests": [self.request], "workers": 5},
                        {"requests": [{}] * 1001}):
            self.assertEqual(self.client.post("/v1/batch", json=payload).status_code, 422)

    def test_adversarial_envelopes(self):
        for endpoint in ("validate", "price", "cashflows", "yield", "curve", "risk", "scenarios", "demand", "batch"):
            for payload in (None, [], {"unexpected": True}):
                with self.subTest(endpoint=endpoint, payload=payload):
                    response = self.client.post("/v1/" + endpoint, content=json.dumps(payload),
                                                headers={"Content-Type": "application/json"})
                    self.assertEqual(response.status_code, 422)
                    self.assertIn("error", response.json())

    def test_cors_denies_unlisted_origin(self):
        response = self.client.options("/v1/price", headers={
            "Origin": "https://untrusted.invalid", "Access-Control-Request-Method": "POST"})
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("access-control-allow-origin", response.headers)

    def test_batch_busy_returns_structured_error(self):
        from bondquant.api import batch_slots
        self.assertTrue(batch_slots.acquire(blocking=False))
        try:
            response = self.client.post("/v1/batch", json={"requests": [self.request]})
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json()["error"]["code"], "busy")
        finally:
            batch_slots.release()
        self.assertEqual(self.client.post("/v1/batch", json={"requests": [self.request]}).status_code, 200)


    def test_public_demo_admission_and_refill(self):
        from bondquant.demo_guard import DemoAdmission
        now = [0.0]
        gate = DemoAdmission(burst=2, refill_per_second=1, clock=lambda: now[0])
        self.assertIsNone(gate.admit())
        self.assertEqual(gate.admit(), 503)
        gate.release()
        self.assertIsNone(gate.admit())
        gate.release()
        self.assertEqual(gate.admit(), 429)
        now[0] += 1
        self.assertIsNone(gate.admit())
        gate.release()

    def test_public_demo_middleware_releases_slots_and_keeps_cors(self):
        from fastapi import FastAPI
        from fastapi.middleware.cors import CORSMiddleware
        from fastapi.testclient import TestClient
        from bondquant.demo_guard import DemoAdmission, DemoGuard
        from unittest.mock import patch

        app = FastAPI()
        @app.post("/v1/example")
        def example():
            return {"status": "ok"}
        app.add_middleware(DemoGuard)
        app.add_middleware(CORSMiddleware, allow_origins=["https://demo.example"],
                           allow_methods=["POST"])
        client = TestClient(app)
        origin = {"Origin": "https://demo.example"}
        with patch("bondquant.demo_guard.DemoAdmission",
                   return_value=DemoAdmission(burst=2, clock=lambda: 0.0)):
            for _ in range(2):
                self.assertEqual(client.post("/v1/example", headers=origin).status_code, 200)
            response = client.post("/v1/example", headers=origin)
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.headers["access-control-allow-origin"], "https://demo.example")
        self.assertEqual(response.json()["error"]["code"], "rate_limited")

    def test_public_workload_bounds_and_local_parity(self):
        from unittest.mock import patch
        from bondquant.demo_guard import limit_demo_workload
        from bondquant.domain.errors import InputError
        from bondquant import api

        limit_demo_workload({"requests": [self.request, {}]})
        for body in ({"requests": [{}] * 101},
                     {"market": {"points": [{}] * 101}},
                     {"shocks": [0] * 22},
                     {"dataset": {"observations": [{}] * 1001}},
                     {"request": {"bond": {"issue_date": "2020-01-01",
                                           "maturity_date": "2060-01-01"}}}):
            with self.assertRaises(InputError):
                limit_demo_workload(body)
        baseline = self.client.post("/v1/price", json={"request": self.request})
        with patch.object(api, "PUBLIC_DEMO", True), patch.object(api, "MAX_BATCH_WORKERS", 2):
            self.assertEqual(self.client.post("/v1/price", json={"request": self.request}).json(),
                             baseline.json())
            self.assertEqual(self.client.post("/v1/batch", json={"requests": [self.request],
                                                                  "workers": 3}).status_code, 422)
            self.assertEqual(self.client.post("/v1/batch", json={"requests": [{}] * 101}).status_code, 422)
