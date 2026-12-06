# Problem 1 – High-Precision Bond Pricing Engine

Candidate Name: [to be provided]
Institution & Roll Identifier: [to be provided]
GitHub Repository Link: https://github.com/abhasj05204/Bond_Quant
Target Commit Hash: [pending submission freeze; exact SHA also provided separately to coordinator]

## 1. Problem Definition
Build a deterministic, high-throughput bond valuation engine handling market data, term-sheet conventions, day counts, cash-flow schedules and demand elasticity.

## 2. Solution Approach with usecase
The CLI validates inputs and generates contractual cash flows, including accrued interest and redemption. Flat-yield pricing discounts these cash flows to settlement and computes clean/dirty prices and implied yield. Market curve pricing is supported; demand analytics estimates constant price elasticity from validated observations and simulates price shocks.

## 3. User Interface Design
The Next.js pricing workstation exposes instrument terms, conventions and valuation inputs, exact API results, discounted cash flows and JSON/CSV exports. Seven analytics workspaces plus overview expose yield inversion, contractual cash flows, custom curves, risk, shock scenarios, demand estimation and batch pricing. Charts use approximate coordinates while exact decimal results remain available.

## 4. System Architecture & Technical Approach
The independent Python core now models immutable term sheets, market snapshots and valuation requests. Decimal arithmetic uses a scoped 34-digit context; day-count fractions use exact rational intermediates before decimal conversion, while explicit holiday calendars govern business-day adjustment. Anchored coupon schedules construct notional reference periods for ICMA; adjusted payment dates remain distinct from accrual dates. Periodic discount factors are (1+y/m)^(-mt); the sum of discounted payments gives dirty price, and accrued interest is subtracted for clean price. A bounded Decimal bisection solves implied yield. Market zero rates are linearly interpolated in day-count time; discount factors are normalized to settlement by D(payment)/D(settlement). FastAPI and CLI reuse this core; Next.js consumes the pricing API. HTTP decoding preserves exact decimals and bounds payloads and batch concurrency.

## 5. Invariants, Concurrency & Edge Conditions
Implemented structural validation, exact decimal parsing, scoped precision, deterministic request summaries, and invalid input tests. Cash-flow tests check principal conservation, contiguous periods, deterministic schedules and settlement filtering. Price monotonicity, notional scaling, yield round trips and concurrent repeatability are tested. Analytical and numerical risk derivatives, notional scaling and shock scenarios are tested. Demand tests check closed-form elasticity, unit invariance, independent OLS and coverage. Batch execution uses bounded process-pool submission and ordered results; tests cover sequential/parallel parity, duplicates and per-row error isolation.

## 6. Empirical Benchmarks & Performance Metrics
Pending actual measurements.

## 7. Trade-Off Analysis & Scalability Limits
Pending profiling, reference validation and 10× workload analysis.

## 8. AI Assistance Audit Log
ChatGPT (GPT-6.2) assisted with planning, scaffolding, domain modelling and tests. The audit documents noncanonical date acceptance, a deeply nested JSON error classification defect, and inherited decimal traps, including their fixes. See `docs/AI_AUDIT_LOG.md`.

*Working draft; not ready for submission.*
