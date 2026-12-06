"""Reproducible mixed-portfolio benchmark; run each case in a fresh process."""
import argparse
import copy
import cProfile
import hashlib
import json
import os
from pathlib import Path
import platform
import pstats
import resource
import statistics
import subprocess
import sys
import time

from bondquant.batch import price_batch
from bondquant.domain.io import load_json

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("fixed_rate", "zero_coupon_yield", "irregular_coupon", "fixed_rate_curve", "zero_coupon")


def portfolio(size):
    templates = [load_json(ROOT / "data/samples" / (name + ".json")) for name in NAMES]
    rows = []
    for i in range(size):
        row = copy.deepcopy(templates[i % len(templates)])
        row["bond"]["bond_id"] = f"BENCH-{i:06d}"
        row["bond"]["face_value"] = str(10000 + (i % 997) * 100)
        rows.append(row)
    return rows


def rss_mib(kind):
    value = resource.getrusage(kind).ru_maxrss
    return value / (1024 ** 2 if sys.platform == "darwin" else 1024)


def case(size, workers):
    rows = portfolio(size)
    start = time.perf_counter()
    result = price_batch(rows, workers=workers)
    elapsed = time.perf_counter() - start
    if result["failed"] or result["succeeded"] != size:
        raise RuntimeError("Benchmark portfolio contains failed valuations")
    parent = rss_mib(resource.RUSAGE_SELF)
    child = rss_mib(resource.RUSAGE_CHILDREN)
    digest = hashlib.sha256(json.dumps(result, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"size": size, "workers": workers, "seconds": elapsed,
            "rows_per_second": size / elapsed, "parent_peak_mib": parent,
            "largest_child_peak_mib": child, "sha256": digest}


def environment():
    cpu = platform.processor()
    if Path("/proc/cpuinfo").exists():
        cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                    if line.startswith("model name")), cpu)
    quota = Path("/sys/fs/cgroup/cpu.max")
    memory = Path("/sys/fs/cgroup/memory.max")
    return {"python": sys.version, "platform": platform.platform(), "cpu": cpu,
            "logical_cpus": os.cpu_count(),
            "affinity_cpus": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
            "cpu_quota": quota.read_text().strip() if quota.exists() else None,
            "memory_limit": memory.read_text().strip() if memory.exists() else None,
            "commit": subprocess.check_output(["git","rev-parse","HEAD"], cwd=ROOT, text=True).strip()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, default=[1000,10000,100000])
    parser.add_argument("--workers", nargs="+", type=int, default=[1,4])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--case", nargs=2, type=int)
    parser.add_argument("--profile", type=int)
    args = parser.parse_args()
    if args.case:
        print(json.dumps(case(*args.case)))
        return
    if args.profile:
        rows = portfolio(args.profile)
        profiler = cProfile.Profile()
        result = profiler.runcall(price_batch, rows)
        if result["failed"]:
            raise RuntimeError("Profile contains failed valuations")
        pstats.Stats(profiler).strip_dirs().sort_stats("cumulative").print_stats(30)
        return
    results = []
    for size in args.sizes:
        hashes = set()
        for workers in args.workers:
            samples = [json.loads(subprocess.check_output(
                [sys.executable, __file__, "--case", str(size), str(workers)], text=True))
                for _ in range(args.repeats)]
            hashes.update(s["sha256"] for s in samples)
            times = [s["seconds"] for s in samples]
            row = {"size":size,"workers":workers,"median_seconds":statistics.median(times),
                   "median_rows_per_second": size/statistics.median(times),
                   "min_seconds":min(times),"max_seconds":max(times),"samples":samples}
            results.append(row)
            print(json.dumps(row), flush=True)
        if len(hashes) != 1:
            raise RuntimeError("Non-deterministic output across repetitions or worker counts")
    report = {"environment":environment(),"results":results}
    if args.output:
        args.output.write_text(json.dumps(report,indent=2)+"\n")
    print("REPORT_START")
    print(json.dumps(report))
    print("REPORT_END")


if __name__ == "__main__":
    main()
