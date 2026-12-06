# Architecture

The core is a modular Python package with no dependency on HTTP, storage or UI. Explicit input dates and market snapshots make valuations reproducible. Dates and monetary inputs are validated at the boundary, and numerical precision is scoped rather than changing global runtime settings.

Core flow: domain → conventions → schedules → cash flows → market discounting → pricing → risk and demand analytics. Batch orchestration reuses the same pricing implementation. The API and CLI are adapters. The dashboard consumes API results and does not duplicate financial formulas.

Implemented scope: fixed-rate and zero-coupon bonds, including supported irregular periods. Unsupported terms are rejected explicitly. Market and demand samples are marked synthetic. Additional instrument types require separate models and reference tests.

No database or queue is required for the initial stateless evaluator. Add infrastructure only if measured workload requirements justify it.

The FastAPI adapter decodes raw JSON with the core Decimal-aware decoder and dispatches synchronous financial work off the event loop. The standalone CLI image remains independent; a separate API image adds HTTP dependencies. API batch concurrency and payloads are bounded per process.

The optional local dashboard is not a public service. The unauthenticated API requires additional ingress controls before public exposure. The standalone sample evaluation needs no external services or runtime dependencies beyond Python and Make.
