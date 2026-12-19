# Queueing, workers and shared arrays

## Diagnose a request before changing parallelism

Map arrival, admission, input preparation, object publication, submission, worker start, device execution, result copy and client completion. Preserve a request ID and distinct attempt IDs for retries in local diagnostics. Use monotonic durations within one clock domain. Do not subtract timestamps on different hosts without a verified alignment.

Measure the union of overlapping waits. Time from submitting a task to receiving its result includes queueing, serialization, transfers and compute. A long wait on a GPU actor alone does not establish GPU saturation. Cross-check device events, CPU utilization and payload bytes. Logical bytes passed to a framework can differ from physical transfers.

| Observation | Small experiment | What might break |
| --- | --- | --- |
| Many small RPCs | Group adjacent work under a byte and latency cap, keeping model order and batch semantics | Batch-dependent numerics, cancellation, deadline misses |
| A full array sent for every crop | In Ray, put an immutable volume once per request and share its reference with audited readers | Object-store spills, strided views, stale inputs, retry mutations |
| Repeated model initialization | Reuse a model on a resident actor keyed by version, device, precision and config | Per-request state leakage, unbounded VRAM, stale weights |
| Idle accelerator between batches | Prepare independent CPU work in parallel with device work | Oversubscription, increased memory, output publication after failure |
| More workers reduce throughput | Sweep worker count against library and native thread budgets | Hidden BLAS, OpenMP, decoder or allocator contention |

## Invariants and tests

- Scope mutable state to one request. Borrow only if read-only access and lifetime are guaranteed by the actual implementation and interface version. Snapshot mutable inputs before asynchronous use. Copy results backed by recycled buffers. Release references on success, timeout and cancellation.
- When overlapping tasks, draw their data dependencies. Stage speculative outputs privately. Check input versions before publishing once at the normal commit point. Preserve failure ordering, cancellation and cleanup.
- Bound queue and in-flight bytes. Test slow consumers, retry after partial failure, mixed placement, worker restart, duplicate submission and concurrent requests with different inputs. Verify no cross-request reuse of case data.
- Benchmark fixed offered load and concurrency separately. Report completed, failed, dropped and retried requests, client p50/p95, successful completions per wall second, queue depth, worker counts, memory and spill. Include drain time. Hold admission and timeout policies fixed. A faster surviving subset with more failures is a regression.
- Keep instrumentation isolated and measure its overhead. Validate lost events and incomplete spans. Compare uninstrumented runs for acceptance. Never attach test workers to a live cluster without explicit authorization.

## Summarize an isolated batch

Use [timeline.py](../scripts/timeline.py) on complete client-side JSON Lines when the repository lacks a trace reader. Normalize **one row per offered request**, including failures, all retries within the request interval and the final drain. Supply an independent offered count. Each interval uses nonnegative integer nanoseconds, positive duration and one shared monotonic clock. Keep IDs synthetic and stage names generic. Supported statuses are `ok`, `failed`, `cancelled` and `dropped`. Nested spans are optional and inherit the clock.

```jsonl
{"id":"a","clock":"local","status":"ok","start_ns":0,"end_ns":12000000,"spans":[{"kind":"wait","start_ns":1000000,"end_ns":10000000}]}
{"id":"b","clock":"local","status":"failed","start_ns":2000000,"end_ns":15000000}
```

Run `python3 scripts/timeline.py batch.jsonl --expected 2` from the skill directory. Throughput counts successful completions over first arrival to last completion, including gaps. Latency statistics cover successes only. p95 requires at least 20 successes. Stage sums count all work. Unions count wall time covered at least once, even across requests. Different kinds can overlap. Never add their unions to infer the critical path, or infer device utilization from waits. A consistent clock label cannot prove synchronization, event completeness or causal dependencies. Check these at collection. A valid summary can still contain failures.
