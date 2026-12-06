# BondQuant

Yubi Engineering Campus Challenge — Problem 1: High-Precision Bond Pricing Engine.

BondQuant values fixed-rate and zero-coupon bonds, including supported irregular coupon schedules. The deterministic Python engine supports yield and curve pricing, implied yield, risk, demand elasticity and ordered portfolio valuation. FastAPI and the Next.js dashboard reuse the same engine.

## Evaluation: one command

From a clean checkout, with Python 3.12.12 and Make installed:

```sh
make run
```

No external packages, API keys, database, network market feed or web server are required for the core sample. This executes five synthetic flat-yield/curve valuations and bond-linked demand estimation. The evaluation workflow enforces 180 seconds including checkout and Python setup. [Measured clean-checkout run](https://github.com/abhasj05204/Bond_Quant/actions/runs/47626186759): 10.479 seconds (9.858 setup, 0.621 sample). Runner provisioning and optional web setup are excluded.

Other examples: `make validate`, `make cashflows`, `make risk`, and `make batch` for portfolios.

On Windows without Make:

```powershell
$env:PYTHONPATH = "src"
python -m bondquant price --input data/samples/fixed_rate.json
python -m bondquant demand --input data/samples/demand.json --bond-request data/samples/fixed_rate.json
```

Docker alternative: `docker build -t bondquant:local .` then `docker run --rm bondquant:local`. The image runs the fixed-rate sample by default.

## Architecture

```text
CLI / FastAPI / Next.js dashboard (via HTTP)
                  |
             Pricing request
                  |
        Domain validation + Decimal context
                  |
      Conventions -> schedules -> cash flows
                  |
          Yield / zero-curve discounting
                  |
       Clean price, dirty price, accrued interest
                  |
        Yield solver / risk / demand / batch
```

The Python core is independent of HTTP and UI. Inputs are explicit dated snapshots; cash flows follow contractual accrual dates and adjusted payment dates. Pricing uses a scoped 34-digit Decimal context. JSON responses serialize financial numbers as decimal strings. Batch processing preserves input order and row errors, uses bounded process-pool submission and supports up to 100,000 rows through the CLI; the HTTP adapter caps batches at 1,000.

## Optional local dashboard

From the repository root:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-api.txt
make api
```

In a second terminal, with Node 22.16.0:

```sh
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. API documentation: http://localhost:8000/docs. Windows users can activate with `.venv\\Scripts\\Activate.ps1`, set `$env:PYTHONPATH = "src"`, and run `python -m uvicorn bondquant.api:app --host 127.0.0.1 --port 8000`. See [frontend guide](frontend/README.md) and [API contract](docs/API.md). For local evaluation only; public hosting is not required by the challenge. The unauthenticated API is not intended for public exposure without ingress controls.

## Verification and performance

- `make test`: core/invariant checks; optional HTTP and QuantLib checks have separate pinned dependencies.
- [Verification guide](docs/VERIFICATION.md): independent references, API, browser, security and reproduction.
- [Benchmarks](benchmarks/README.md): 1k/10k/100k portfolios, three-repetition independent runs and same-runner comparison. At 100k/four workers, the paired case took 19.539s vs 23.110s baseline, with identical output hashes. The 100k paired case has one repetition per version; independent results provide repeated measurements.
- [AI assistance audit](docs/AI_AUDIT_LOG.md): actual defects, diagnosis and fixes.

## Repository map

| Path | Responsibility |
|---|---|
| src/bondquant | Independent domain, conventions, schedules, pricing, analytics, CLI and HTTP adapters |
| tests | Unit, invariant, adversarial and independent reference checks |
| data | Explicit synthetic inputs and calendar examples |
| frontend | Eight-page analytics dashboard and browser tests |
| benchmarks | Runner, raw observations and comparison report |
| docs | Engineering contracts and design decisions |

Design references: [architecture](docs/ARCHITECTURE.md), [domain](docs/DOMAIN_MODEL.md), [conventions](docs/CONVENTIONS.md), [cash flows](docs/CASHFLOWS.md), [pricing](docs/PRICING.md), [curves](docs/MARKET_CURVES.md), [risk](docs/RISK.md), [demand](docs/DEMAND.md), [batch](docs/BATCH.md).

## Scope

Market and demand data are synthetic examples, not live feeds or evidence of predictive performance. The curve accepts zero-rate inputs; it does not bootstrap par instruments. Floating-rate, callable, puttable and inflation-linked instruments are outside the implemented scope. QuantLib comparisons are double-precision reference checks, not proof of 34-digit accuracy. The dashboard plots approximate numeric coordinates; tables and exports preserve exact strings. No mixed-currency portfolio total is calculated.

See [SUBMISSION.md](SUBMISSION.md) for the competition write-up. The coordinator receives the exact frozen Git commit externally; a commit cannot contain its own final hash.
