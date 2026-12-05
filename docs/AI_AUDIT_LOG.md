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
