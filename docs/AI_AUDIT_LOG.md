# AI assistance audit

## Phase 1

- Tool: ChatGPT (GPT-6.2), used for planning, scaffolding and review.
- Human review required: financial scope, submission details and reproducibility checks.
- Environment limitation: package registry access and Docker runtime were unavailable during scaffolding.
- Observed defect: the initial AI-generated smoke parser accepted compact ISO dates such as `20260101` even though the intended input format is `YYYY-MM-DD`. Python `date.fromisoformat` accepts multiple ISO forms. Reproduced the acceptance, added a canonical round-trip format check and a regression case in `test_invalid_samples`. This is a boundary validation defect, not a financial pricing defect.
