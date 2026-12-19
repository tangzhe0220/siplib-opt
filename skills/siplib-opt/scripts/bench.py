"""Run a trusted Python adapter in paired AB/BA order with differential checks."""

import argparse
import copy
import json
import math
import platform
import runpy
import statistics
import sys
from pathlib import Path
from time import perf_counter_ns

from compare import Mismatch, add_tolerance, compare, tolerances


def load_adapter(path):
    namespace = runpy.run_path(str(path.resolve()))
    namespace.setdefault("sync", lambda: None)
    namespace.setdefault("observe", lambda data, result: result)
    for name in ("prepare", "baseline", "candidate", "sync", "observe"):
        if name not in namespace or not callable(namespace[name]):
            raise ValueError(f"adapter must define {name}()")
    return namespace


def timed(adapter, arm, case, seed):
    data = adapter["prepare"](case, seed)
    sync, fn = adapter["sync"], adapter[arm]
    sync()
    start = perf_counter_ns()
    result = fn(data)
    sync()
    elapsed = perf_counter_ns() - start
    if elapsed <= 0:
        raise ValueError("call below clock resolution, batch more work")
    # Freeze the first arm before a second invocation can reuse its buffers.
    snapshot = copy.deepcopy(adapter["observe"](data, result))
    if snapshot is None:
        raise ValueError(
            "no observable output, define observe(data, result) for in-place work"
        )
    return elapsed, snapshot


def summarize(rows, target):
    ratios = [a / b for a, b in rows]
    summary = {
        "median_speedup": statistics.median(ratios),
        "wins": sum(r > 1 for r in ratios),
        "pairs": len(rows),
    }
    for arm, times in zip(("baseline", "candidate"), zip(*rows)):
        summary[arm + "_median_ms"] = statistics.median(times) / 1e6
        if len(times) >= 20:
            rank = math.ceil(0.95 * len(times))
            summary[arm + "_p95_ms"] = sorted(times)[rank - 1] / 1e6
    if target is not None:
        hits = sum(r >= target and r > 1 for r in ratios)
        summary["target_met"] = hits * 4 >= len(rows) * 3
    summary["pairs_ns"] = rows
    return summary


def experiment(adapter, case, args, rules):
    rows = []
    for i in range(-args.warmup, args.pairs):
        seed = args.seed + i + args.warmup
        arms = ("baseline", "candidate")
        if i % 2:
            arms = arms[::-1]
        samples = {arm: timed(adapter, arm, case, seed) for arm in arms}
        a, b = samples["baseline"], samples["candidate"]
        try:
            compare(a[1], b[1], rules)
        except Mismatch as exc:
            raise Mismatch(f"case {case!r}, seed {seed}: {exc}") from exc
        if i >= 0:
            rows.append([a[0], b[0]])
        del samples, a, b
    return summarize(rows, args.require_speedup)


def markdown(report):
    print("## Paired benchmark\n")
    print(
        f"{report['runtime']} · {report['pairs']} pairs per case · "
        f"{report['warmup']} warm-up pairs · seed {report['seed']}"
    )
    print("\n| Case | Baseline ms | Candidate ms | Speedup | Wins | Target |")
    print("| --- | ---: | ---: | ---: | ---: | --- |")
    for name, s in report["cases"].items():
        target = {None: "—", True: "met", False: "missed"}[s.get("target_met")]
        label = name.replace("|", r"\|").replace("\n", " ")
        print(
            f"| {label} | {s['baseline_median_ms']:.5g} | "
            f"{s['candidate_median_ms']:.5g} | {s['median_speedup']:.3f}× | "
            f"{s['wins']}/{s['pairs']} | {target} |"
        )
    print(
        "\nTimes are medians. Speedup is the median paired ratio. "
        "All observed outputs matched under the specified rules."
    )
    if report["target"] is not None:
        print(f"Target: ≥{report['target']}× and faster in ≥75% of pairs per case.")
    if report["tolerances"]:
        print("Tolerance rules (absolute, relative):", json.dumps(report["tolerances"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("adapter", type=Path)
    parser.add_argument("--case", action="append", help="repeat for each workload")
    parser.add_argument("--pairs", type=int, default=10)
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--require-speedup", type=float, help="per-case minimum factor")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    add_tolerance(parser)
    args = parser.parse_args()
    if args.pairs < 4 or args.pairs % 2 or args.warmup < 0:
        parser.error("choose an even number of pairs >= 4 and nonnegative warmup")
    target = args.require_speedup
    if target is not None and (not math.isfinite(target) or target < 1):
        parser.error("speedup factor must be finite and >= 1")
    cases = args.case or ["default"]
    if len(cases) != len(set(cases)):
        parser.error("duplicate case")
    try:
        rules = tolerances(args.tolerance)
        adapter = load_adapter(args.adapter)
        results = {case: experiment(adapter, case, args, rules) for case in cases}
    except Mismatch as exc:
        print(f"mismatch: {exc}", file=sys.stderr)
        return 1
    except (ValueError, OSError, ImportError) as exc:
        parser.error(str(exc))
    report = {
        "runtime": f"Python {platform.python_version()} {platform.system()} {platform.machine()}",
        "seed": args.seed,
        "warmup": args.warmup,
        "pairs": args.pairs,
        "order": "AB/BA",
        "tolerances": rules,
        "target": target,
        "outputs_match": True,
        "cases": results,
    }
    if args.format == "markdown":
        markdown(report)
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
    if any(s.get("target_met") is False for s in results.values()):
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
