# Problem 1 – High-Precision Bond Pricing Engine

Candidate Name: Harshita Jaiswal
Institution & Roll Identifier: Vellore Institute of Technology Bhopal | 23bce11331
GitHub Repository Link: https://github.com/abhasj05204/Bond_Quant
Target Commit Hash: 8456439eb7317a133702bbce9093e262117783d3 (pre-freeze source/report revision; the final report-inclusive commit SHA is supplied to the coordinator separately; no source changes after this revision)

## 1. Problem Definition
Build a deterministic, high-throughput bond valuation engine handling market data, term-sheet conventions, day counts, cash-flow schedules and demand elasticity.

## 2. Solution Approach with usecase
1. Supply a term sheet, explicit valuation/settlement dates and yield or dated zero-rate snapshot.
2. Validate terms, generate contractual cash flows and compute accrued interest.
3. Discount to settlement; inspect clean/dirty prices, implied yield, risk or portfolio results.
4. Fit price-demand elasticity on supplied observations and explore price shocks.

A stateless Decimal core favors reproducibility over binary floating-point speed. Local CLI evaluation needs no database, network feed or public hosting.

## 3. User Interface Design
The Next.js pricing workstation exposes instrument terms, conventions and valuation inputs, exact API results, discounted cash flows and JSON/CSV exports. Seven analytics workspaces plus overview expose yield inversion, contractual cash flows, editable curve queries, risk, shock scenarios, demand estimation and batch pricing. Charts use approximate coordinates while exact decimal results remain available.

## 4. System Architecture & Technical Approach
The independent Python core models immutable term sheets, market snapshots and valuation requests. Decimal arithmetic uses a scoped 34-digit context; day-count fractions use exact rational intermediates before decimal conversion, while explicit holiday calendars govern business-day adjustment. Anchored coupon schedules construct notional reference periods for ICMA; adjusted payment dates remain distinct from accrual dates. Periodic discount factors are (1+y/m)^(-mt); the sum of discounted payments gives dirty price, and accrued interest is subtracted for clean price. A bounded Decimal bisection solves implied yield. Market zero rates are linearly interpolated in day-count time; discount factors are normalized to settlement by D(payment)/D(settlement). FastAPI and CLI reuse this core; Next.js consumes the pricing API. HTTP decoding preserves exact decimals and bounds payloads and batch concurrency.

## 5. Invariants, Concurrency & Edge Conditions
Implemented structural validation, exact decimal parsing, scoped precision, deterministic request summaries, and invalid input tests. Cash-flow tests check principal conservation, contiguous periods, deterministic schedules and settlement filtering. Price monotonicity, notional scaling, yield round trips and concurrent repeatability are tested. Analytical and numerical risk derivatives, notional scaling and shock scenarios are tested. Demand tests check closed-form elasticity, unit invariance, independent OLS and coverage. Batch execution uses bounded process-pool submission and ordered results; tests cover sequential/parallel parity, duplicates and per-row error isolation.

## 6. Empirical Benchmarks & Performance Metrics
Five synthetic bond presets with varied notionals and unique IDs; timed runs include process startup and result construction, exclude input generation and hashing. Three repetitions per configuration on Linux/Python 3.12.12, four logical CPUs (AMD EPYC 7763 optimized runner). Optimized median times for 1k/10k/100k bonds: 0.787/7.802/77.725 seconds sequential; 0.578/4.012/38.986 seconds with four workers (2,565 bonds/s at 100k). Parent peak RSS at 100k: 231.73 MiB sequential, 243.79 MiB parallel; largest child 127.29 MiB (not aggregate). All output hashes matched baseline. Independent matrices used different CPU models. A separate same-runner AMD EPYC 9V45 comparison achieved 19.539s versus 23.110s baseline at 100k/four workers (1.183x, 5,118 bonds/s), with exact hash parity. Paired 1k/10k cases used three repetitions; paired 100k used one. Raw measurements and profiling are in benchmarks/. Clean-checkout CLI evaluation at ff95688 took 10.479s including checkout and Python setup (180s budget; Actions run 47626186759).

## 7. Trade-Off Analysis & Scalability Limits
Compact serialization and registry reuse reduced profiled calls by 27.4%. Decimal discounting remains costly. A million-row portfolio exceeds the 100k cap; partition and stream results, preserve global indices and apply bounded admission. Linear throughput extrapolation is about 390 seconds, not a measured result. QuantLib reference tests and adversarial checks pass.

## 8. AI Assistance Audit Log
ChatGPT (GPT-6.2) assisted with design, code, tests and documentation. AI-generated parsing accepted compact ISO dates because Python's parser permits them; canonical round-trip validation and regression tests fixed this. A separate generated JSON editor silently collapsed duplicate keys; strict key scanning fixed it. The benchmark trigger initially excluded its own workflow path; correcting the filter enabled measurement. See `docs/AI_AUDIT_LOG.md`.

