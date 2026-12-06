# Empirical benchmarks

Run on Linux (Python 3.12) from the repository root:

```sh
PYTHONPATH=src python benchmarks/run.py --profile 1000
PYTHONPATH=src python benchmarks/run.py --sizes 1000 10000 100000 --workers 1 4 --repeats 3 --output benchmark.json
```

The fixed mixed portfolio cycles five synthetic presets with distinct bond identifiers and varied face values. Each timed case runs in a fresh process, measures batch valuation including process startup and result construction, and excludes dataset construction and result hashing. SHA-256 covers complete canonical JSON output. Parent and largest terminated child peak RSS are separate metrics, not simultaneous aggregate memory. Three repetitions report median and range, not per-bond latency percentiles.

Baseline: [35fa6e3 workflow](https://github.com/abhasj05204/Bond_Quant/actions/runs/47623154384).
Optimized: [cd16af5 workflow](https://github.com/abhasj05204/Bond_Quant/actions/runs/47623186146).

## Scalability considerations

At 10x the current 100,000-row cap (one million rows), materializing all inputs and outputs would increase retained memory approximately linearly for a similar instrument mix. The present interface intentionally rejects that size. Bounded submission limits queued work, not total result storage. Partition into independently validated chunks, retain deterministic global row indices, stream results to disk or object storage, and use bounded admission control. Worker count should be selected using measured CPU quota and throughput; process overhead and heterogeneous schedules can limit scaling. This is a design projection, not a measured million-row result.

Optimizations preserve 34-digit arithmetic and pricing formulas, skip unwanted serialization, reuse calendar registries per chunk and settlement curve time, and avoid spawning more workers than chunks. Full regression tests protect ordering, detailed output and malformed-row isolation.

Measured results and numerical comparison remain pending completion of the benchmark workflows.
