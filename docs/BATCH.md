# Batch pricing

Run `make batch` or:

```sh
PYTHONPATH=src python -m bondquant batch --input data/samples/batch.json --workers 2
```

Input is a JSON array of existing pricing requests, with up to 100,000 rows and a 128 MiB CLI file limit. Workers default to one and may range from 1 to 32. Repeat `--calendar` to provide shared holiday calendars. Use `--include-cashflows` for full single-bond detail; the default returns price summaries.

The Python entry point is `bondquant.batch.price_batch`. It accepts a list or tuple of request mappings or typed PricingRequest objects and a collection of HolidayCalendar objects. Each outcome contains its zero-based index and either a result or a structured InputError. Duplicate bond identifiers are allowed. Invalid batch configuration or malformed JSON rejects the whole batch; individual financial input errors do not. Unexpected programming or process failures propagate rather than being misreported as invalid instruments. CLI exit status zero means the batch ran, not that every row succeeded; inspect failed.

One worker runs directly. Multiple workers use a spawn-based process pool, ordered chunk futures, chunks of 32 and bounded submission windows. Each row uses the original pricing engine and scoped Decimal context. Shared calendar definitions are immutable and one registry is reused per sequential batch or parallel chunk rather than attempting to pickle mapping proxies. Call the parallel Python API from an importable module with a main guard on spawn platforms.

Results contain no timing or worker-dependent fields, so the same input produces the same output across worker counts. No portfolio totals are calculated across currencies. Inputs and outputs are still materialized in memory; compact output skips cash-flow serialization but does not eliminate per-bond computation. Process startup, serialization, chunk-level registry reconstruction and unequal bond maturities may limit scaling. Throughput and optimal worker count remain to be measured in Phase 14; parallelism is not a measured speedup claim.
