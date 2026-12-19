# Paired measurements and output checks

Use a repository benchmark when one exists. These dependency-light Python 3.9+ helpers support trusted local experiments on pure or resettable workloads. Paths below are relative to the directory containing `SKILL.md`. They never install dependencies. Adapters are executable code, with the same permissions as the caller. Inspect them first. Set a wall-time limit through the outer runner. Use small synthetic inputs initially.

## Choose the right boundary

- For a function, time the entire call including setup the real caller must pay. Batch very short calls inside each arm. Avoid mixing independent trials with iterations inside one call.
- For a CLI, isolate output paths and include process startup if users pay it. For cold start, persistent caches, global threads, mixed native runtimes or shared GPU allocators, run separate processes in balanced order. The bundled paired script reuses one interpreter.
- For services, follow [scheduling.md](scheduling.md). Do not use microbenchmark p95 as service latency.
- Hold revision per arm, hardware, device placement, inputs, compiler flags, warm-up state, thread limits and background load fixed. Record these alongside the output. Check an unchanged-versus-unchanged run when expected gains are small. Inspect paired dispersion and order effects. Increase samples or declare uncertainty if noise can explain the effect.

## Define an adapter

Create a local Python file outside the skill with these functions. Imported project modules must be available to its interpreter. For example, from a trusted project root run `PYTHONPATH=. python3 /path/to/siplib-opt/scripts/bench.py adapter.py` to import local project modules. Keep adapter stdout quiet. Supply a real baseline from an independent version or reference, never an alias to the new implementation.

```python
def prepare(case, seed):
    import random

    rng = random.Random(seed)
    return [rng.randrange(1000) for _ in range({"default": 500, "large": 5000}[case])]


def baseline(data):
    return sorted(data)[-1]


def candidate(data):
    return max(data)
```

- `prepare(case, seed)` runs separately before each arm, outside the clock. Return equivalent independent data, using the seed for **all** randomness. Put any preprocessing needed by just one implementation inside that arm. Reset shared state, caches and mutable fixtures as required.
- `baseline(data)` and `candidate(data)` must complete the work, including consumption of lazy results. Optionally implement `sync()` for pending work. It runs before timing and again inside timing after the arm. For CUDA, synchronize the device actually used.
- Optional `observe(data, result)` returns an eager contract snapshot after timing. Include mutated inputs or stable normalized metadata when relevant. The default returns the result. A top-level None is rejected. For an in-place algorithm return the modified state from this hook. Each snapshot is deep-copied before the other arm can reuse buffers. For large volumes, budget for the copies and run performance measurements separately if memory pressure distorts timing.
- Test exceptions, unsupported inputs, nondeterminism, concurrency and cache lifetime separately. The benchmark stops at an exception. It cannot prove that the two functions implement the intended semantics.

## Run and interpret

```sh
python3 scripts/bench.py /path/to/adapter.py --case default --case large --pairs 20 --format markdown
python3 scripts/bench.py /path/to/adapter.py --require-speedup 1.05
python3 scripts/profile_workload.py /path/to/adapter.py --kind cpu --sort time
python3 scripts/profile_workload.py /path/to/adapter.py --arm candidate --kind memory
python3 scripts/profile_workload.py /path/to/adapter.py --arm candidate --kind cuda --device 0
```

Each measured pair alternates AB then BA, starting with AB. Seeds start at `--seed`, increasing by one per pair including warm-ups. Every pair is checked. JSON includes raw `[baseline_ns, candidate_ns]` pairs, medians, wins and nearest-rank p95 at 20+ pairs. Speedup is the median of paired baseline/candidate ratios. It can differ from the ratio of medians. The Markdown table is a compact summary.

Exit 0 means outputs matched and any requested target was met. Without a target, even a slowdown returns 0. A mismatch exits 1, invalid options or contracts exit 2, and a missed target exits 3. An adapter failure invalidates the run. Require a complete report. The optional target requires a strict win at or above the requested factor in at least 75% of pairs **for each case**. This screening heuristic has no statistical confidence guarantee. Inspect the slow tail and practical budgets separately.

Use CPU profiling for Python call structure. A time charged to a blocking call may be waiting. Memory mode measures traced allocations during one arm after preparation, including its live result. It cannot establish whole-process RSS, native workspace or device usage. CUDA mode needs PyTorch with a real device and reports current-stream event time and process allocator peaks. See [accelerators.md](accelerators.md). Compare arms in separate clean runs. Never substitute profiled timings for acceptance runs.

## Compare saved results

```sh
python3 scripts/compare.py old.json new.json --tolerance /metrics/scores 1e-6 0
python3 scripts/compare.py old.npy new.npy
```

Use strict JSON with unique keys or numeric `.npy` files (optional NumPy, pickle disabled). In adapters use ordinary Python dictionaries with string keys, lists, tuples, bytes, strings, integers, booleans, null, finite floats and plain NumPy bool, integer or real arrays up to 64 bits. Normalize other types first. File metadata outside these snapshots is not checked.

Types, array dtypes, shapes, keys, ordering of sequences and values must match. Mapping order is ignored. Equality is numeric, so signed zero compares equal. For bitwise contracts compare raw bytes and metadata. Reject NaN and infinity.

Each repeated `--tolerance POINTER ATOL RTOL` applies only to a float scalar, nonempty flat list of floats or float array at that exact JSON Pointer (`~1` for slash, `~0` for tilde, `''` for root). The same flags work with `bench.py`. Check `abs(candidate - reference) <= ATOL + RTOL * abs(reference)`. Unused or duplicate rules are errors. Never grant a tolerance to discrete fields.

## Close the loop

Report verdict and scope first. Include caller, workloads, primary budget, absolute timings, ratio, sample count, resource tradeoffs, error contract, artifacts and limitations. Cite the command and build or revision where reproducibility matters. If one size regresses, identify the affected region and test dispatch or revert that candidate. Label a synthetic result as such.
