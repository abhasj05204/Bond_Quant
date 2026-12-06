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

## Measured results (December 6, 2026)

Three repetitions per configuration; medians in seconds. All 36 timed cases succeeded and hashes match across versions, workers and repetitions.

| Rows | Baseline 1 worker | Baseline 4 workers | Optimized 1 worker | Optimized 4 workers |
|---:|---:|---:|---:|---:|
| 1,000 | 0.675 | 0.458 | 0.787 | 0.578 |
| 10,000 | 6.608 | 3.148 | 7.802 | 4.012 |
| 100,000 | 66.863 | 30.299 | 77.725 | 38.986 |

Raw repetitions, hashes, RSS and environment: [baseline.json](baseline.json), [optimized.json](optimized.json).

Both runners used four logical CPUs and Python 3.12.12 on Ubuntu 24.04, but baseline was AMD EPYC 9V74 and optimized was AMD EPYC 7763. The optimized wall times are higher; this uncontrolled comparison cannot establish the causal performance effect of the changes. No speedup against baseline is claimed. On the optimized runner, four workers are 1.99x faster than one at 100k (2,565 rows/s); median parent peak RSS is 231.73 MiB (one worker) or 243.79 MiB (four), and largest child peak is 127.29 MiB (not aggregate memory).

## Profiling evidence

At 1,000 rows, baseline recorded 2,417,091 function calls; optimized recorded 1,755,691 (27.4% fewer). Serialization cumulative time was 0.267s vs 0.068s, and working-decimal validations fell from 68,800 to 24,000. Discounting remained a major cumulative cost (8,000 calls in each profile). Profile wall times are hardware-dependent and profiling adds overhead.

A linear, explicitly unmeasured extrapolation of optimized 100k throughput to one million rows gives about 390 seconds with four workers, ignoring partition setup, I/O and memory pressure. The existing limit prevents a single million-row batch. See scaling architecture above.

## Controlled comparison

The [paired workflow](https://github.com/abhasj05204/Bond_Quant/actions/runs/47623925704) completed successfully on AMD EPYC 9V45, Python 3.12.12. Both revisions ran on the same runner, alternating order for repeated cases. Raw evidence: [paired.json](paired.json).

| Rows | Workers | Baseline (s) | Optimized (s) | Speedup |
|---:|---:|---:|---:|---:|
| 1,000 | 1 | 0.492 | 0.424 | 1.160x |
| 1,000 | 4 | 0.348 | 0.328 | 1.060x |
| 10,000 | 1 | 5.045 | 4.185 | 1.206x |
| 10,000 | 4 | 2.361 | 1.989 | 1.187x |
| 100,000 | 1 | 50.160 | 43.297 | 1.159x |
| 100,000 | 4 | 23.110 | 19.539 | 1.183x |

The 1k and 10k cases report medians of three repetitions; 100k has one paired repetition per worker configuration. All paired hashes matched. The 100k four-worker run achieved 5,118 rows/s and 15.45% lower wall time (1.183x speedup). This is same-runner evidence, not a universal hardware-independent guarantee. The separate three-repetition matrices above remain the memory and repeatability evidence. A linear extrapolation on the paired runner gives about 195 seconds for one million rows, excluding extra overhead; the conservative earlier runner projection remains about 390 seconds. Neither is measured at one million rows.
