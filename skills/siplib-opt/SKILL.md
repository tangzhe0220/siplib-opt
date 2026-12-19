---
name: siplib-opt
description: "Profile and optimize slow algorithms, numerical code and inference pipelines while preserving results. Use for performance audits, runtime or memory regressions, latency, throughput, CPU/GPU bottlenecks and measured native acceleration (性能优化、算法加速、性能排查、降低内存或显存). Excludes style-only refactors, SEO and model accuracy tuning."
---

# siplib-opt · Simple Library Optimization

Find what limits the user's workload. Spend complexity only where measured benefit justifies maintenance. Respond in the user's language.

## Select scope

Respect explicit constraints first. A request to inspect only takes precedence over any optimization mode.

| Mode | When | Outcome |
| --- | --- | --- |
| `audit` | Analysis only, 只分析、先别改 | Inspect code, traces and existing results. Rank bottlenecks, evidence, confidence and cheapest next experiment. No edits, generated files, installs, builds, service changes or write-producing commands. Run a bounded read-only check only when safe and allowed. |
| `quick` | Small, local or time-limited fix | Target one demonstrated cost. Keep the diff local, verify a representative case and an edge case. State limits of the evidence. |
| `deep` | Default for an optimization request | Trace the real caller, compare alternatives, implement the smallest effective change, run regression and workload checks. |
| `extreme` | Aggressive exploration or 极致优化 | Also evaluate algorithm redesign, native kernels and scheduling as justified by the profile. Change one variable at a time and retain a reversible reference path during evaluation. |

## Work from the caller

1. **Define success.** Identify the entry point, scale, typical and adverse inputs, and the primary metric. Separate single-request latency, sustained throughput and peak memory. Use the user's budgets. When unspecified, infer from the caller, state assumptions and protect other important metrics. Read local instructions, benchmarks and prior regressions first.
2. **Freeze the contract.** Keep an independent reference and representative, permitted inputs before editing. Check types, ordering and ties, exceptions, mutation, ownership and state across calls. Preserve behavior exactly by default. Apply only documented or explicitly approved error bounds to named continuous values. A new approximation, lower precision or behavior change needs agreement before adoption. For volumes, labels or geometry read [imaging.md](references/imaging.md).
3. **Measure the critical path.** Reproduce outside production using an existing trusted harness when possible. Separate cold start, steady state, preprocessing, transport, compute and output. Count overlapping intervals once. If no representative run is possible, label hypotheses, test what is available and leave a reproducible measurement plan. Do not invent a baseline. Read [measurement.md](references/measurement.md) for paired experiments, script contracts, profiling and reporting.
4. **Choose by evidence.** Estimate the ceiling. For a non-overlapping fraction `f` sped up by `k`, total speedup is at most `1 / (1 - f + f/k)` with everything else fixed. Prefer eliminating work over accelerating it. Use only the relevant notes below. Stop exploring when the goal is met or the remaining gain cannot justify the change.
5. **Validate independently.** Test correctness first, including edge cases and failure paths. Verify which implementation actually ran. Then compare complete calls under matched conditions across sizes, including cases likely to lose. A faster kernel alone cannot establish application speedup. Investigate regressions. Narrow dispatch, revise, or remove only your own unsuccessful changes. Preserve concurrent user work.
6. **Report a decision.** Give the bottleneck and evidence, what changed or was declined, absolute before/after values with units, ratio, sample counts, uncertainty, exact checks and any exceptions. Distinguish measured facts from estimates. Include commands or a local reproduction path, remaining risks and rollback when relevant. Keep a quick answer short. For an audit, stop at the findings and plan.

## Load only the relevant optimization notes

- [algorithms.md](references/algorithms.md) for asymptotics, Python, NumPy, sparse layouts and memory traffic.
- [native.md](references/native.md) for Rust, C++, FFI, SIMD, differential replay and break-even dispatch.
- [accelerators.md](references/accelerators.md) for GPU inference, CUDA, Triton and device memory.
- [scheduling.md](references/scheduling.md) for Ray, workers, queueing, shared arrays and service throughput. Use [timeline.py](scripts/timeline.py) for single-clock request intervals.

## Boundaries

Use the project's own tools where they cover the contract. The optional local [benchmark](scripts/bench.py), [comparator](scripts/compare.py) and [profiler](scripts/profile_workload.py) are for trusted workloads only. Inspect adapters before executing them. Bound runs, keep sensitive artifacts local, and use synthetic or approved de-identified fixtures. Do not send inputs to external services. A mode does not authorize deployment, live traffic replay, new infrastructure or destructive actions.
