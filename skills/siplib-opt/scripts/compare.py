"""Compare local output snapshots. NumPy is optional for real-valued arrays."""

import argparse
import json
import math
import sys
from pathlib import Path


class Mismatch(Exception):
    """An observed difference, distinct from an unsupported test contract."""


def tolerances(rows):
    """Map JSON pointers to (absolute, relative) bounds for floating leaves."""
    result = {}
    for path, absolute, relative in rows:
        if path in result or (path and not path.startswith("/")):
            raise ValueError("expected unique JSON pointers")
        bounds = float(absolute), float(relative)
        if not all(math.isfinite(x) and x >= 0 for x in bounds):
            raise ValueError("tolerances must be finite and nonnegative")
        result[path] = bounds
    return result


def add_tolerance(parser):
    parser.add_argument(
        "--tolerance",
        nargs=3,
        action="append",
        default=[],
        metavar=("POINTER", "ATOL", "RTOL"),
        help="named float, flat float list or float ndarray only. Use '' for root",
    )


def _near(a, b, bounds):
    # Scale only when subtraction or the bound overflows. The reference is a.
    atol, rtol = bounds
    delta = abs(a - b)
    limit = atol + rtol * abs(a)
    if math.isfinite(delta) or math.isfinite(limit):
        return delta <= limit
    scale = max(abs(a), abs(b))
    return abs(a / scale - b / scale) <= atol / scale + rtol * (abs(a) / scale)


def _arrays(a, b, bounds, where):
    import numpy as np

    if type(a) is not np.ndarray or type(b) is not np.ndarray:
        raise ValueError(f"{where}: normalize array subclasses first")
    if a.shape != b.shape or a.dtype != b.dtype:
        raise Mismatch(f"{where}: shape or dtype differs")
    if a.dtype.kind not in "biuf" or a.dtype.itemsize > 8:
        raise ValueError(f"{where}: unsupported array dtype")
    floating = a.dtype.kind == "f"
    if bounds is not None and not floating:
        raise ValueError(f"{where}: tolerance requires floating values")
    # Iterate in bounded buffers, including reversed and strided arrays.
    chunks = np.nditer(
        [a, b],
        flags=["external_loop", "buffered", "zerosize_ok"],
        buffersize=65536,
        order="C",
    )
    for x, y in chunks:
        if floating and not (np.isfinite(x).all() and np.isfinite(y).all()):
            raise Mismatch(f"{where}: nonfinite value")
        if bounds is None:
            ok = np.array_equal(x, y)
        else:
            x, y = x.astype(np.float64), y.astype(np.float64)
            atol, rtol = bounds
            with np.errstate(over="ignore"):
                delta = np.abs(x - y)
                limit = atol + rtol * np.abs(x)
            ok = bool((delta <= limit).all())
            overflow = np.isinf(delta) & np.isinf(limit)
            if ok and overflow.any():
                ok = all(
                    _near(float(u), float(v), bounds)
                    for u, v in zip(x[overflow], y[overflow])
                )
        if not ok:
            raise Mismatch(f"{where}: array values differ")


def compare(reference, candidate, rules=None):
    """Require equal structure, types, finite values and explicit scoped bounds."""
    rules = rules or {}
    used = set()

    def visit(a, b, path):
        where = path or "<root>"
        if type(a) is not type(b):
            raise Mismatch(f"{where}: type differs")
        bounds = rules.get(path)
        if bounds is not None:
            used.add(path)
        if type(a).__module__.split(".")[0] == "numpy":
            _arrays(a, b, bounds, where)
        elif type(a) is float:
            if not (math.isfinite(a) and math.isfinite(b)):
                raise Mismatch(f"{where}: nonfinite value")
            if not _near(a, b, bounds or (0, 0)):
                raise Mismatch(f"{where}: float differs")
        elif bounds is not None:
            if type(a) is not list or not a or any(type(x) is not float for x in a):
                raise ValueError(f"{where}: tolerance requires a floating leaf")
            if len(a) != len(b):
                raise Mismatch(f"{where}: length differs")
            for x, y in zip(a, b):
                if (
                    type(y) is not float
                    or not math.isfinite(x)
                    or not math.isfinite(y)
                    or not _near(x, y, bounds)
                ):
                    raise Mismatch(f"{where}: float list differs")
        elif type(a) is dict:
            if any(type(k) is not str for obj in (a, b) for k in obj):
                raise ValueError(f"{where}: expected string keys")
            if a.keys() != b.keys():
                raise Mismatch(f"{where}: fields differ")
            for key in a:
                token = key.replace("~", "~0").replace("/", "~1")
                visit(a[key], b[key], f"{path}/{token}")
        elif type(a) in (list, tuple):
            if len(a) != len(b):
                raise Mismatch(f"{where}: length differs")
            for i, (x, y) in enumerate(zip(a, b)):
                visit(x, y, f"{path}/{i}")
        elif type(a) in (bool, int, str, bytes, type(None)):
            if a != b:
                raise Mismatch(f"{where}: value differs")
        else:
            raise ValueError(f"{where}: normalize unsupported output type")

    visit(reference, candidate, "")
    if used != set(rules):
        raise ValueError("unused tolerance pointer")


def _unique(items):
    data = dict(items)
    if len(data) != len(items):
        raise ValueError("duplicate JSON key")
    return data


def load(path):
    if path.suffix.lower() == ".json":
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    if path.suffix.lower() == ".npy":
        import numpy as np

        return np.load(path, allow_pickle=False, mmap_mode=None)
    raise ValueError("use .json or .npy files")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    add_tolerance(parser)
    args = parser.parse_args()
    try:
        compare(load(args.reference), load(args.candidate), tolerances(args.tolerance))
    except Mismatch as exc:
        print(f"mismatch: {exc}", file=sys.stderr)
        return 1
    except (ValueError, ImportError, OSError, EOFError, OverflowError) as exc:
        parser.error(str(exc))
    print("match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
