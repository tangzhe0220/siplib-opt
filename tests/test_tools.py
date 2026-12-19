"""End-to-end CLI checks and deterministic decisions on synthetic timings."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "skills/siplib-opt/scripts"
sys.path.insert(0, str(TOOLS))
import bench
import timeline


def cli(script, *args, status=0, env=None):
    run = subprocess.run(
        [sys.executable, "-B", str(TOOLS / script), *args],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
        cwd=ROOT,
    )
    if run.returncode != status:
        raise AssertionError((run.returncode, run.stderr, run.stdout))
    return run


class PairedTests(unittest.TestCase):
    def test_balance_fresh_inputs_and_sync(self):
        order = []
        syncs = []

        def arm(key, data):
            order.append((key, data[0]))
            return data.pop()

        adapter = {
            "prepare": lambda case, seed: [seed],
            "baseline": lambda d: arm("A", d),
            "candidate": lambda d: arm("B", d),
            "sync": lambda: syncs.append(1),
            "observe": lambda data, result: [data, result],
        }
        args = SimpleNamespace(pairs=4, warmup=2, seed=10, require_speedup=None)
        result = bench.experiment(adapter, "sample", args, {})
        self.assertEqual(len(result["pairs_ns"]), 4)
        self.assertEqual("".join(k for k, s in order), "ABBAABBAABBA")
        self.assertEqual([s for k, s in order], [i // 2 + 10 for i in range(12)])
        self.assertEqual(len(syncs), 24)

    def test_screen_and_p95(self):
        rows = [[2_000_000, 1_000_000]] * 15 + [[1_000_000, 4_000_000]] * 5
        summary = bench.summarize(rows, 1.5)
        self.assertTrue(summary["target_met"])
        self.assertEqual(summary["median_speedup"], 2)
        self.assertEqual(summary["candidate_p95_ms"], 4)
        self.assertFalse(bench.summarize(rows[1:], 1.5)["target_met"])
        self.assertFalse(bench.summarize([[5, 5]] * 4, 1)["target_met"])
        self.assertNotIn("candidate_p95_ms", bench.summarize(rows[:4], None))

    def test_cross_case_gate(self):
        run = cli(
            "bench.py",
            "examples/lookups.py",
            "--case",
            "small",
            "--case",
            "default",
            "--pairs",
            "4",
            "--require-speedup",
            "1e15",
            status=3,
        )
        report = json.loads(run.stdout)
        self.assertTrue(report["outputs_match"])
        self.assertEqual(set(report["cases"]), {"small", "default"})
        self.assertFalse(report["cases"]["small"]["target_met"])

    def test_invalid_experiments(self):
        for args in (
            ["--warmup", "-1"],
            ["--pairs", "5"],
            ["--require-speedup", "nan"],
            ["--case", "a", "--case", "a"],
        ):
            cli("bench.py", "examples/lookups.py", *args, status=2)

    def test_in_place_and_reused_buffer(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.py"
            base = "def prepare(case, seed): return []\n"
            funcs = "def baseline(d): d.append(1)\ndef candidate(d): d.append(2)\n"
            path.write_text(base + funcs, encoding="utf-8")
            cli("bench.py", path, status=2)
            path.write_text(
                base + funcs + "def observe(d,r): return d\n", encoding="utf-8"
            )
            run = cli("bench.py", path, status=1)
            self.assertIn("seed 42", run.stderr)
            path.write_text(
                base + "buffer = [0]\n"
                "def baseline(d): buffer[0] = 1; return buffer\n"
                "def candidate(d): buffer[0] = 2; return buffer\n",
                encoding="utf-8",
            )
            run = cli("bench.py", path, status=1)
            self.assertEqual(run.stdout, "")
            self.assertIn("mismatch", run.stderr)

    def test_json_and_markdown_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            x, y = [Path(tmp) / name for name in ["a.json", "b.json"]]
            x.write_text('{"v": 1.0}', encoding="utf-8")
            y.write_text('{"v": 1.00001}', encoding="utf-8")
            cli("compare.py", x, y, status=1)
            cli("compare.py", x, y, "--tolerance", "/v", "0.00002", "0")
            cli("compare.py", x, y, "--tolerance", "", "1", "0", status=2)
        result = cli(
            "bench.py",
            "examples/lookups.py",
            "--format",
            "markdown",
            "--pairs",
            "4",
            "--warmup",
            "0",
        )
        self.assertIn("default", result.stdout)
        self.assertIn("/4", result.stdout)

    def test_cpu_and_memory(self):
        profile = cli("profile_workload.py", "examples/lookups.py", "--top", "10")
        self.assertIn("baseline", profile.stdout)
        memory = cli(
            "profile_workload.py",
            "examples/lookups.py",
            "--kind",
            "memory",
            "--arm",
            "candidate",
        )
        stats = json.loads(memory.stdout)
        self.assertGreaterEqual(stats["traced_peak_bytes"], stats["traced_live_bytes"])
        self.assertGreater(stats["traced_live_bytes"], 0)

    def test_cuda_unavailable(self):
        run = subprocess.run(
            [
                sys.executable,
                "-BS",
                str(TOOLS / "profile_workload.py"),
                "examples/lookups.py",
                "--kind",
                "cuda",
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(run.returncode, 2)
        self.assertIn("torch", run.stderr)
        self.assertFalse(run.stdout)

    @unittest.skipUnless(shutil.which("rustc"), "optional rustc")
    def test_rust_ffi(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp) / "runs.dll" if os.name == "nt" else Path(tmp) / "runs.so"
            subprocess.run(
                [
                    "rustc",
                    "--edition=2021",
                    "-O",
                    "--crate-type=cdylib",
                    "examples/runs.rs",
                    "-o",
                    lib,
                ],
                cwd=ROOT,
                check=True,
                timeout=60,
            )
            result = cli(
                "bench.py",
                "examples/runs.py",
                "--case",
                "empty",
                "--case",
                "small",
                "--case",
                "default",
                "--pairs",
                "4",
                env=dict(os.environ, SIPLIB_RUNS_LIBRARY=str(lib)),
            )
            self.assertTrue(json.loads(result.stdout)["outputs_match"])


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.a = {
            "id": "a",
            "clock": "client",
            "start_ns": 0,
            "end_ns": 10_000_000,
            "status": "ok",
            "spans": [{"kind": "wait", "start_ns": 1_000_000, "end_ns": 7_000_000}],
        }
        self.b = {
            "id": "b",
            "clock": "client",
            "start_ns": 3_000_000,
            "end_ns": 20_000_000,
            "status": "failed",
            "spans": [{"kind": "wait", "start_ns": 5_000_000, "end_ns": 9_000_000}],
        }

    def test_overlap_and_failed_drain(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "batch.jsonl"
            file.write_text(
                "\n".join(map(json.dumps, [self.a, self.b])), encoding="utf-8"
            )
            result = json.loads(cli("timeline.py", file, "--expected", "2").stdout)
            cli("timeline.py", file, "--expected", "3", status=2)
        self.assertEqual(result["successful_per_second"], 50)
        self.assertEqual(result["success_median_ms"], 10)
        self.assertEqual(result["request_union_ms"], 20)
        self.assertEqual(result["all_spans_union_ms"], 8)
        self.assertEqual(result["spans_by_kind"]["wait"]["sum_ms"], 10)
        self.assertNotIn("success_p95_ms", result)

    def test_nested_and_disjoint(self):
        self.assertEqual(timeline.union_ns([(5, 7), (0, 6), (1, 3), (9, 10)]), 8)

    def test_reject_invalid_traces(self):
        for patch in (
            {"id": "a"},
            {"clock": "other"},
            {"status": "unknown"},
            {"start_ns": -1},
            {"end_ns": 4},
            {"end_ns": True},
            {"spans": [{**self.b["spans"][0], "clock": "other"}]},
        ):
            with self.assertRaises(ValueError):
                timeline.summarize([self.a, {**self.b, **patch}], 2)

    def test_failed_batch(self):
        result = timeline.summarize([self.b], 1)
        self.assertEqual(result["successful_per_second"], 0)
        self.assertNotIn("success_median_ms", result)
