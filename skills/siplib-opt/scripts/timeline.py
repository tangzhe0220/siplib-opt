"""Summarize a complete, single-clock batch of request records in JSON Lines."""

import argparse
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path


def union_ns(spans):
    covered = end = 0
    for start, stop in sorted(spans):
        covered += max(0, stop - max(start, end))
        end = max(end, stop)
    return covered


def interval(row):
    start, end = row["start_ns"], row["end_ns"]
    if type(start) is not int or type(end) is not int or not 0 <= start < end:
        raise ValueError("expected positive-duration, nonnegative ns intervals")
    return start, end


def summarize(records, expected):
    seen = set()
    clocks = set()
    statuses = Counter()
    spans = defaultdict(list)
    successful = []
    requests = []
    for row in records:
        name, clock, status = row["id"], row["clock"], row["status"]
        if not all(type(x) is str and x for x in (name, clock, status)):
            raise ValueError("expected nonempty string id, clock and status")
        if name in seen or status not in {"ok", "failed", "cancelled", "dropped"}:
            raise ValueError("duplicate request or unsupported status")
        seen.add(name)
        clocks.add(clock)
        statuses[status] += 1
        start, stop = interval(row)
        requests.append((start, stop))
        if status == "ok":
            successful.append(stop - start)
        if not isinstance(row.get("spans", []), list):
            raise TypeError("spans must be a list")
        for span in row.get("spans", []):
            a, b = interval(span)
            kind = span["kind"]
            if not isinstance(kind, str) or not kind or not start <= a < b <= stop:
                raise ValueError("invalid kind or span outside the request")
            if span.get("clock", clock) != clock:
                raise ValueError("mixed clocks")
            spans[kind].append((a, b))
    if len(clocks) != 1 or len(seen) != expected:
        raise ValueError("expected one clock and the declared request count")
    elapsed = max(b for _, b in requests) - min(a for a, _ in requests)
    result = {
        "requests": len(seen),
        "statuses": dict(statuses),
        "batch_ms": elapsed / 1e6,
        "successful_per_second": len(successful) * 1e9 / elapsed,
        "request_union_ms": union_ns(requests) / 1e6,
        "spans_by_kind": {
            k: {
                "count": len(v),
                "sum_ms": sum(b - a for a, b in v) / 1e6,
                "union_ms": union_ns(v) / 1e6,
            }
            for k, v in spans.items()
        },
        "all_spans_union_ms": union_ns(p for group in spans.values() for p in group)
        / 1e6,
    }
    if successful:
        result["success_median_ms"] = statistics.median(successful) / 1e6
    if len(successful) >= 20:
        result["success_p95_ms"] = (
            sorted(successful)[math.ceil(0.95 * len(successful)) - 1] / 1e6
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    parser.add_argument("--expected", type=int, required=True, help="offered requests")
    args = parser.parse_args()
    try:
        with args.records.open(encoding="utf-8") as stream:
            result = summarize((json.loads(line) for line in stream), args.expected)
    except (KeyError, OSError, ValueError, TypeError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
