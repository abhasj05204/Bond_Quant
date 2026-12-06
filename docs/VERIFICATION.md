# Verification and security

## Reproduce the checks

- Core and invariants: `PYTHONPATH=src python -m unittest discover -s tests -v`.
- Independent reference: install requirements-reference.txt and run `PYTHONPATH=src python -m unittest discover -s tests/reference -v`.
- HTTP: install requirements-api-test.txt and run `PYTHONPATH=src python -m unittest tests.unit.test_api -v`.
- Browser: install frontend dependencies with npm ci, build, start the API and frontend on ports 8000 and 3000, install Chromium with npx playwright install, and run npx playwright test tests --workers=1 from frontend.
- Security: npm audit --audit-level=high in frontend; pip-audit -r requirements-api.txt for API dependencies.

## Evidence

The Phase 13 baseline (70e4fdb) passed core, independent reference, HTTP and frontend workflows. The initial dependency audit (run 47620799615) reported three npm package findings and 18 Python advisory entries, including duplicate entries. Resolution run 47621166736 produced a registry-generated npm lockfile and compatible Python dependency pins; its build, typecheck and audits passed. The repository now uses those manifests and the normal workflows test the integrated stack. Consult Actions for the exact final commit's results, rather than treating the isolated resolution run as final release evidence.

## Adversarial scope

Fixed-seed yield round trips, monotonicity, clean/dirty reconciliation, thread-local Decimal isolation, process batch parity, malformed rows, strict JSON boundaries, CORS rejection, batch admission recovery and browser input validation. QuantLib comparisons are independent references, not proof of correctness for all instruments.

## Remaining operational constraints

Dependency scanning is not a penetration test. The API has no authentication or distributed rate limiting; public deployment requires ingress controls and explicit CORS configuration. Market and demand samples are synthetic. Benchmark throughput and memory are measured separately in Phase 14.
