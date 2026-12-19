"""Inspect one trusted adapter arm. Run timed comparisons without these probes."""

import argparse
import cProfile
import json
import pstats
import sys
import tracemalloc
from pathlib import Path

from bench import load_adapter


def profile(adapter, args):
    fn = adapter[args.arm]
    sync = adapter["sync"]
    if args.kind == "cuda":
        import torch

        if not torch.cuda.is_available():
            raise ValueError("CUDA unavailable in this PyTorch runtime")
        cuda = torch.cuda
        device = args.device
        cuda.set_device(device)

        def sync():
            adapter["sync"]()
            cuda.synchronize(device)

    for i in range(args.warmup):
        data = adapter["prepare"](args.case, args.seed + i + 1)
        value = fn(data)
        sync()
        del value, data

    data = adapter["prepare"](args.case, args.seed)
    sync()
    if args.kind == "cpu":
        profiler = cProfile.Profile()
        with profiler:
            result = fn(data)
            sync()
        pstats.Stats(profiler).strip_dirs().sort_stats(args.sort).print_stats(args.top)
        return

    if args.kind == "memory":
        if tracemalloc.is_tracing():
            raise ValueError("start a fresh process with tracemalloc disabled")
        tracemalloc.start()
        try:
            result = fn(data)
            sync()
            current, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        metrics = {"traced_live_bytes": current, "traced_peak_bytes": peak}
    else:
        cuda.reset_peak_memory_stats(device)
        initial = cuda.memory_allocated(device)
        start = cuda.Event(enable_timing=True)
        end = cuda.Event(enable_timing=True)
        start.record()
        result = fn(data)
        end.record()
        sync()
        metrics = {
            "device": device,
            "current_stream_ms": start.elapsed_time(end),
            "initial_allocated_bytes": initial,
            "peak_allocated_bytes": cuda.max_memory_allocated(device),
            "peak_reserved_bytes": cuda.max_memory_reserved(device),
        }
    del result
    print(json.dumps({"arm": args.arm, "kind": args.kind, **metrics}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("adapter", type=Path)
    parser.add_argument("--case", default="default")
    parser.add_argument("--arm", choices=["baseline", "candidate"], default="baseline")
    parser.add_argument("--kind", choices=["cpu", "memory", "cuda"], default="cpu")
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--sort", choices=["time", "cumulative"], default="cumulative")
    parser.add_argument("--top", type=int, default=15)
    parser.add_argument("--device", type=int, default=0)
    args = parser.parse_args()
    if args.warmup < 0 or args.top < 1 or args.device < 0:
        parser.error("invalid warmup, top count or device")
    try:
        profile(load_adapter(args.adapter), args)
    except (ValueError, OSError, ImportError, RuntimeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
