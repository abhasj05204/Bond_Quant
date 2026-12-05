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
