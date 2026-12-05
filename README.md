# BondQuant

Yubi Engineering Campus Challenge — Problem 1: High-Precision Bond Pricing Engine.

BondQuant is a fixed-income valuation engine with a planned REST API and analytics dashboard. The financial core will remain independent of the web application.

## Run the foundation

Requires Python 3.12+ and Make. No third-party Python packages are needed for this phase.

```sh
make run
make validate
make cashflows
make test
```

On Windows without Make:

```powershell
$env:PYTHONPATH = "src"
python -m bondquant smoke --input data/samples/engine.json
python -m unittest discover -s tests -v
```

`make run` currently checks the sample input and emits a deterministic foundation response. It does **not** price bonds yet. The final evaluation command will run actual end-to-end valuations and must complete within 180 seconds, including the required setup.

## Structure

- `src/bondquant`: independent financial core and entry points
- `tests`: automated checks
- `data/samples`: synthetic sample inputs
- `frontend`: Next.js dashboard foundation
- `benchmarks`: benchmark scripts and measured outputs (planned)
- `docs`: architecture, development plan and AI audit

The pricing flow will be term validation → conventions → schedule → cash flows → discounting → valuation → analytics. CLI and API will call the same core.

## Development status

Phase 2 provides immutable financial input models, decimal policy, strict JSON ingestion and structural validation for fixed-rate and zero-coupon bonds. Phase 3 adds day-count fractions, business-day adjustments, bounded holiday calendars and anchored month arithmetic. Phase 4 generates coupon schedules, remaining cash flows, redemption and accrued interest. Discounting and bond valuation are not yet implemented. See [cash-flow conventions](docs/CASHFLOWS.md). See [conventions](docs/CONVENTIONS.md). Use `make validate` to validate three synthetic financial requests. See [domain model](docs/DOMAIN_MODEL.md) for units, bounds and limitations. The frontend uses a committed npm lockfile and `npm ci`; production build and typecheck passed in GitHub Actions on Node 22.16.0. Python smoke tests and Docker execution passed in CI. See `docs/PHASES.md` for the remaining work.
