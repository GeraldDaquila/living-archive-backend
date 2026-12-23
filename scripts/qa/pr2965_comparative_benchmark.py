#!/usr/bin/env python3
"""Paired, low-volume HTTP latency benchmark for isolated PR QA deployments."""
import argparse
import json
import math
import os
import statistics
import time
import urllib.error
import urllib.request


def percentile(values, p):
    ordered = sorted(values)
    if not ordered:
        return None
    index = max(0, min(len(ordered) - 1, math.ceil((p / 100) * len(ordered)) - 1))
    return ordered[index]


def request(url, method, payload, timeout):
    data = None if method == "GET" else json.dumps(payload).encode("utf-8")
    headers = {"Accept": "application/json", "User-Agent": "LivingArchive-PR2965-QA-Benchmark/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            response.read()
            status = response.status
    except urllib.error.HTTPError as exc:
        exc.read()
        status = exc.code
    elapsed_ms = (time.perf_counter() - start) * 1000
    return elapsed_ms, status


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", default=os.environ.get("BASELINE_URL"), required=not bool(os.environ.get("BASELINE_URL")))
    parser.add_argument("--candidate", default=os.environ.get("CANDIDATE_URL"), required=not bool(os.environ.get("CANDIDATE_URL")))
    parser.add_argument("--path", default=os.environ.get("BENCHMARK_PATH", "/"))
    parser.add_argument("--method", choices=("GET", "POST"), default=os.environ.get("BENCHMARK_METHOD", "GET"))
    parser.add_argument("--payload", default=os.environ.get("BENCHMARK_PAYLOAD", "{}"))
    parser.add_argument("--warmup", type=int, default=int(os.environ.get("WARMUP", "5")))
    parser.add_argument("--iterations", type=int, default=int(os.environ.get("ITERATIONS", "30")))
    parser.add_argument("--timeout", type=float, default=float(os.environ.get("REQUEST_TIMEOUT_SECONDS", "120")))
    parser.add_argument("--output", default="pr2965-benchmark-results.json")
    args = parser.parse_args()

    if not args.path.startswith("/") or args.iterations < 5 or args.warmup < 0:
        raise SystemExit("path must begin with /; iterations must be >=5; warmup must be >=0")
    try:
        payload = json.loads(args.payload)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"payload must be valid JSON: {exc}")
    if not isinstance(payload, (dict, list)):
        raise SystemExit("payload must be a JSON object or array")

    targets = {
        "baseline": args.baseline.rstrip("/") + args.path,
        "candidate": args.candidate.rstrip("/") + args.path,
    }
    statuses = {}
    for label, url in targets.items():
        elapsed, status = request(url, args.method, payload, args.timeout)
        statuses[label] = status
        if not 200 <= status < 300:
            raise SystemExit(f"{label} preflight failed: HTTP {status} at {url}")

    for _ in range(args.warmup):
        for label in ("baseline", "candidate"):
            _, status = request(targets[label], args.method, payload, args.timeout)
            if not 200 <= status < 300:
                raise SystemExit(f"{label} warmup failed: HTTP {status}")

    samples = {"baseline": [], "candidate": []}
    # Alternate order to reduce systematic first/second-target bias.
    for i in range(args.iterations):
        order = ("baseline", "candidate") if i % 2 == 0 else ("candidate", "baseline")
        for label in order:
            elapsed, status = request(targets[label], args.method, payload, args.timeout)
            if not 200 <= status < 300:
                raise SystemExit(f"{label} measured request failed: HTTP {status} on iteration {i + 1}")
            samples[label].append(elapsed)

    summary = {}
    for label, values in samples.items():
        summary[label] = {
            "n": len(values),
            "median_ms": round(statistics.median(values), 3),
            "p95_ms": round(percentile(values, 95), 3),
            "min_ms": round(min(values), 3),
            "max_ms": round(max(values), 3),
            "statuses": sorted(set([statuses[label]])),
        }
    summary["comparison"] = {
        "median_change_percent_candidate_vs_baseline": round(
            (summary["candidate"]["median_ms"] / summary["baseline"]["median_ms"] - 1) * 100, 2
        ) if summary["baseline"]["median_ms"] else None,
        "p95_change_percent_candidate_vs_baseline": round(
            (summary["candidate"]["p95_ms"] / summary["baseline"]["p95_ms"] - 1) * 100, 2
        ) if summary["baseline"]["p95_ms"] else None,
    }
    summary["configuration"] = {
        "path": args.path, "method": args.method, "warmup": args.warmup,
        "iterations": args.iterations, "timeout_seconds": args.timeout,
        "payload_bytes": len(args.payload.encode("utf-8")),
        "note": "Single-host paired HTTP timing; not a concurrency/load-capacity test."
    }
    with open(args.output, "w", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
