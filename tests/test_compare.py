"""Output contracts and negative controls."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills/siplib-opt/scripts")
)
from compare import Mismatch, compare, load, tolerances

try:
    import numpy as np
except ImportError:
    np = None


class OutputTests(unittest.TestCase):
    def test_labels_and_units_are_exact(self):
        a = {"labels": [1, 2], "spacing": [0.8], "scores": [0.7]}
        rules = tolerances([("/scores", 1e-5, 0)])
        compare(a, {**a, "scores": [0.700001]}, rules)
        for patch in ({"labels": [1, 3]}, {"spacing": [0.800001]}, {"scores": [0.8]}):
            with self.subTest(patch=patch), self.assertRaises(Mismatch):
                compare(a, {**a, **patch}, rules)

    def test_type_shape_order(self):
        for a, b in [
            (1, True),
            (1.0, 1),
            ([1], [1, 2]),
            ([1], (1,)),
            ({"x": 1}, {"y": 1}),
            ([1, 2], [2, 1]),
        ]:
            with self.subTest(a=a, b=b), self.assertRaises(Mismatch):
                compare(a, b)

    def test_nonfinite_even_when_equal(self):
        for x in (float("nan"), float("inf"), -float("inf")):
            with self.assertRaises(Mismatch):
                compare(x, x, tolerances([("", 1, 1)]))

    def test_overflow_does_not_pass(self):
        with self.assertRaises(Mismatch):
            compare(1.7e308, -1.7e308, tolerances([("", 0, 1.1)]))

    def test_reference_relative_bound(self):
        rules = tolerances([("/a~1b~0/0", 0, 0.1)])
        compare({"a/b~": [10.0]}, {"a/b~": [9.0]}, rules)
        with self.assertRaises(Mismatch):
            compare({"a/b~": [9.0]}, {"a/b~": [10.0]}, rules)

    def test_bad_tolerances(self):
        for items in [
            [("/x", 0, 0)] * 2,
            [("", -1, 0)],
            [("", 0, "nan")],
            [("x", 0, 0)],
            [("", "inf", 0)],
        ]:
            with self.assertRaises(ValueError):
                tolerances(items)
        for value in (True, 42, [1], "x", [1.0, 1], {"x": 1.0}):
            with self.assertRaises(ValueError):
                compare(value, value, tolerances([("", 1, 1)]))
        with self.assertRaises(ValueError):
            compare(1.0, 1.0, tolerances([("/typo", 1, 1)]))

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text('{"label":1,"label":2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load(path)


@unittest.skipIf(np is None, "optional NumPy")
class ArrayTests(unittest.TestCase):
    def test_shape_and_dtype(self):
        a = np.arange(6)
        for b in (a.astype(np.float32), a.reshape(2, 3)):
            with self.assertRaises(Mismatch):
                compare(a, b)
        with self.assertRaises(ValueError):
            compare(a, a, tolerances([("", 0.1, 0)]))

    def test_large_strided_and_empty(self):
        a = np.arange(200001, dtype=np.float64)[::-2]
        b = a.copy()
        compare(a, b)
        b[-1] += 0.001
        with self.assertRaises(Mismatch):
            compare(a, b)
        compare(a, b, tolerances([("", 0.002, 0)]))
        compare(a[:0], b[:0])

    def test_finite_only(self):
        for x in (np.inf, np.nan):
            with self.assertRaises(Mismatch):
                compare(np.array([x]), np.array([x]))

    def test_float16_and_extreme_bounds(self):
        for dtype, x in [(np.float16, 65000), (np.float64, 1.7e308)]:
            a = np.array([x], dtype=dtype)
            with self.assertRaises(Mismatch):
                compare(a, -a, tolerances([("", 0, 1.1)]))

    def test_npy_no_pickle(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "result.npy"
            np.save(f, np.array([1, 2], dtype=np.uint8))
            compare(load(f), np.array([1, 2], dtype=np.uint8))
            np.save(f, np.array([None], dtype=object))
            with self.assertRaises(ValueError):
                load(f)
