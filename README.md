# BondQuant

Yubi Engineering Campus Challenge — Problem 1: High-Precision Bond Pricing Engine.

BondQuant is a fixed-income valuation engine with a REST API and pricing workstation. The financial core is independent of the web application.

## Run the engine

Requires Python 3.12 (CI pins 3.12.12) and Make. The core sample needs no third-party packages.

```sh
make run
make validate
make cashflows
make price
make curve
make risk
make demand
make test
```

On Windows without Make:

```powershell
$env:PYTHONPATH = "src"
python -m bondquant price --input data/samples/fixed_rate.json
python -m unittest discover -s tests -v
```

`make run` now executes five synthetic flat-yield and curve valuations plus bond-linked demand estimation. The evaluation workflow enforces a 180-second budget including clean repository checkout, Python setup and sample execution. On GitHub Actions run 47624946054 (revision a73421b), the total was 8.536 seconds (8.071 setup, 0.465 sample). Runner provisioning and optional web deployment are outside this measurement. [Evaluation evidence](https://github.com/abhasj05204/Bond_Quant/actions/runs/47624946054). `make validate` and the `smoke` CLI remain available for input checks.

## Structure

- `src/bondquant`: independent financial core and entry points
- `tests`: automated checks
- `data/samples`: synthetic sample inputs
- `frontend`: Next.js dashboard foundation
- `benchmarks`: reproducible benchmark scripts, raw measurements and paired comparison
- `docs`: architecture, development plan and AI audit

The pricing flow is term validation → conventions → schedule → cash flows → discounting → valuation → analytics. CLI and API call the same core.

## Development status

Phase 2 provides immutable financial input models, decimal policy, strict JSON ingestion and structural validation for fixed-rate and zero-coupon bonds. Phase 3 adds day-count fractions, business-day adjustments, bounded holiday calendars and anchored month arithmetic. Phase 4 generates coupon schedules, remaining cash flows, redemption and accrued interest. Phase 5 implements periodic flat-yield valuation, clean and dirty prices, individual discounted cash flows and bounded yield inversion. Phase 6 adds market snapshots, linear zero-rate interpolation, explicit extrapolation and settlement-normalized curve pricing. See [market curves](docs/MARKET_CURVES.md). See [pricing mathematics](docs/PRICING.md). See [cash-flow conventions](docs/CASHFLOWS.md). See [conventions](docs/CONVENTIONS.md). Use `make validate` to validate three synthetic financial requests. See [domain model](docs/DOMAIN_MODEL.md) for units, bounds and limitations. The frontend uses a committed npm lockfile and `npm ci`; production build and typecheck passed in GitHub Actions on Node 22.16.0. Python smoke tests and Docker execution passed in CI. See `docs/PHASES.md` for the remaining work.

Phase 7 adds analytical yield duration and convexity, numerical effective sensitivities for yield and curve pricing, and rate/spread shock scenarios. See [risk analytics](docs/RISK.md).

Phase 8 implements midpoint arc elasticity, Decimal log-log OLS, model diagnostics and bond-linked price scenarios. See [demand elasticity](docs/DEMAND.md).

Phase 9 adds ordered batch valuation with sequential and process-based execution, per-row financial errors and compact results. Run `make batch`; see [batch pricing](docs/BATCH.md) for the contract and limits.

Phase 10 exposes the core through FastAPI. Install `requirements-api.txt`, run `make api`, and open http://localhost:8000/docs. See [HTTP API](docs/API.md) for request contracts, limits and Docker execution.

Phase 11 connects the Next.js pricing workstation to the API. See [frontend setup](frontend/README.md) for local execution, synthetic presets, valuation output and exports.

Phase 12 adds seven analytics destinations alongside the overview: pricing, cash flows, yield curve, risk, scenarios, demand and batch. All financial results are computed by the API; charts are approximate visualizations of exact returned decimal values. See [frontend guide](frontend/README.md).

Verification: see [test and security evidence](docs/VERIFICATION.md) for reproduction commands, adversarial scope and dependency audit history.
