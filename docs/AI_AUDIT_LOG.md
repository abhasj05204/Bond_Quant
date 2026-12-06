# AI assistance audit

## Phase 1

- Tool: ChatGPT (GPT-6.2), used for planning, scaffolding and review.
- Human review required: financial scope, submission details and reproducibility checks.
- Environment limitation: package registry access and Docker runtime were unavailable during scaffolding.
- Observed defect: the initial AI-generated smoke parser accepted compact ISO dates such as `20260101` even though the intended input format is `YYYY-MM-DD`. Python `date.fromisoformat` accepts multiple ISO forms. Reproduced the acceptance, added a canonical round-trip format check and a regression case in `test_invalid_samples`. This is a boundary validation defect, not a financial pricing defect.

## Phase 2

- Tool: ChatGPT (GPT-6.2), assisted with domain schemas, numerical policy, tests and review.
- CI run 47524938967 exposed a failure in the adversarial JSON test: a 2,000-level nested array was accepted by the JSON parser and subsequently rejected as an invalid request shape instead of an invalid JSON document. The original implementation relied on interpreter recursion behavior. A separate local reproduction confirmed that the parser can decode such a nested array. Added an explicit 32-level nesting limit before parsing, accounting for quoted strings and escapes, and regression coverage.
- Review also reproduced a decimal isolation defect: a Context constructed without explicit traps inherited a modified DefaultContext.Inexact trap, causing recurring division to fail. The fix specifies traps, flags, rounding and exponent limits explicitly, with a regression test that changes DefaultContext and restores it.
- Neither issue was a pricing result defect; pricing is not implemented yet.

## Phase 3

- Tool: ChatGPT (GPT-6.2), assisted with date conventions, calendar rules, tests and documentation.
- Review identified a weakness in the initial AI-generated reference-period validator: checking each adjacent pair independently allows a grid such as Jan 31, Feb 29, Mar 29 to pass, even though no single nominal coupon roll day generates all three dates. Replaced pairwise day checks with intersection of possible nominal roll days over the full grid, and added a regression test for February drift.
- Review also found that modified date adjustment at the maximum/minimum representable date could raise before trying the reverse direction. The bounded in-month search now returns to the fallback path on overflow, with tests for both limits.
- QuantLib is an independent test-only reference, not the pricing implementation. The comparison uses double-precision tolerance, and does not prove exact 34-digit parity.

## Phase 4

- ChatGPT (GPT-6.2) assisted with schedule construction, cash flows, CLI, regression and reference tests.
- Review identified a valid explicit-stub schedule that the initial implementation rejected: Jan 31 and Feb 29 on a monthly grid with EOM disabled. The last explicit coupon is clipped, so anchoring exclusively to Feb 29 loses the nominal day 31. The generator now tries the explicit first coupon as a fallback and requires the last coupon to lie on that same grid. Regression coverage verifies the following notional date is Mar 31.
- Calendar file ingestion initially used an unrestricted JSON reader separate from the existing request parser. Reused the bounded reader and tested duplicate key rejection rather than introducing a second validation policy.
- Reference comparisons cover ordinary fixed-rate and zero-coupon bonds and explicit stubs. The non-ex-coupon entitlement policy is intentionally explicit; reference parity is not claimed for every delayed or early coupon settlement case.

## Phase 5

- ChatGPT (GPT-6.2) assisted with discounting, yield pricing, inversion, CLI, reference tests and review.
- Review identified a mismatch between the solver's original term-sheet decimal input bounds and the larger price outputs produced by valid large notionals. The solver now accepts bounded working-precision monetary values, including their serialized decimal strings. A large-notional round-trip regression verifies both representations.
- Review refined the adjusted ICMA timing rule: for a preceding payment inside the active accrual period, the reference-period fraction to actual payment replaces a mixed ACT/365F subtraction. Other adjusted-date cases have an explicitly documented policy rather than an unsupported claim of universal market parity.
- QuantLib comparisons are double precision reference checks, not a proof of 34-digit accuracy. The engine's bisection and numerical range limits are documented separately.

## Phase 6

- ChatGPT (GPT-6.2) assisted with curve construction, market input, pricing integration and tests.
- Review identified that chronological node ordering alone does not ensure strictly increasing day-count tenors: 30E/360 can map Jan 30 and Jan 31 to the same tenor. The curve constructor rejects coincident tenors, with a regression case.
- Review also changed displayed discount horizons from a direct settlement-to-payment fraction to the difference of snapshot-relative tenors, ensuring consistency with normalization even for nonadditive conventions.
- Curve inputs are zero rates, not quoted par instruments; no bootstrap or live feed is claimed. Synthetic samples are explicitly labeled.

## Phase 7

- ChatGPT (GPT-6.2) assisted with analytical and numerical risk measures, scenario repricing, CLI, tests and review.
- CI run 47530173900 exposed an avoidable rounding error: the single-payment Macaulay duration was 5.000000000000000000000000000000001 instead of 5 because the implementation multiplied the present value by time before dividing by price. The revised implementation first computes normalized present-value weights, preserving an exact weight of one for a single cash flow. Closed-form regression checks cover the zero-coupon case.
- Risk outputs distinguish derivative-based DV01 and the actual one-basis-point upward repricing loss (PV01). These names are explicitly defined because market terminology varies.

## Phase 8

- ChatGPT (GPT-6.2) assisted with demand models, estimation, scenario integration and verification.
- CI run 47559526841 caught a wrong AI-generated test expectation: for price 100 to 300 and quantity 100 to 0, midpoint percentage changes are +100% and -200%, so arc elasticity is -2, not -4. The implemented formula was correct; the independent hand calculation corrected the test, not the formula.
- Constant observed quantity is treated explicitly as zero elasticity and undefined R-squared, avoiding artificial residual noise from rounded logarithms. Synthetic observations are illustrative; fitted diagnostics do not establish causal elasticity or out-of-sample predictive accuracy.

## Phase 10 — API container readiness

ChatGPT generated a Docker smoke check that retried connection refusals but not connection resets. The integration job passed while the container job failed with curl exit 56 immediately after docker run (run 47561898962). The port could accept a connection before Uvicorn was ready. The readiness probe now retries all transport errors with bounded connection and request timeouts. Final CI is the verification gate.

## Phase 11 — Browser runner compatibility

The generated browser workflow used ubuntu-latest with Playwright 1.51.1. Run 47562657033 passed the production build and typecheck but failed before browser execution because the runner resolved to unsupported Ubuntu 26.04. Pinning Ubuntu 24.04 preserves the browser test rather than skipping it. The same run reported npm audit warnings (including a critical advisory); dependency remediation and a fresh audit are required before public deployment.

## Phase 13 — Strict browser JSON and dependency remediation

The generated Phase 12 JSON editor used JSON.parse after checking numeric tokens. Duplicate keys were silently collapsed before reaching the strict Python parser. Phase 13 added duplicate-key detection (including escaped keys), depth and size limits and browser regression coverage. The dependency audit run 47620799615 found three npm package findings and 18 Python advisory entries. Isolated resolution run 47621166736 produced an audited npm lockfile and compatible Python pins, with no known vulnerabilities reported in that environment. The committed versions require a full regression run; audits are not a guarantee of application security.

## Phase 14 — Benchmark trigger and controlled comparison

The generated benchmark workflow initially omitted its own path from the push filter. No benchmark was triggered when that workflow was added. Commit 35fa6e3 corrected the path filter; run 47623154384 then executed successfully. Separate baseline and optimized jobs used different CPU models (EPYC 9V74 and 7763), making raw timing differences unsuitable as a causal optimization claim. A same-runner comparison (47623925704, EPYC 9V45) isolated hardware differences, alternated execution order for repeated cases, and checked exact result hashes. The 100k paired case used one repetition, so the result is reported as an observation rather than a universal speed guarantee.

## Phase 15 — Submission verification

ChatGPT (GPT-6.2) assisted with the evaluation timing gate, final documentation and repository verification. A fresh checkout and Python setup plus the sample took 10.479s on run 47626186759. The candidate supplied the registration details. Public cloud hosting is excluded from the competition submission; no public production-security claim is made. The final target commit SHA must be recorded outside the commit itself to avoid self-reference.
