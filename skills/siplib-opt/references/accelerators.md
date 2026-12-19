# Accelerators and inference

## Account for asynchronous work

Keep device, driver, precision, model revision, shape distribution, batch, stream policy and memory limit comparable. Split initialization, compilation, transfers, kernel execution, postprocessing and end-to-end latency. Record cold and warm runs separately.

For an isolated GPU operation, use events on the executing stream and wait for the end event. Join dependent streams. For caller latency synchronize the selected device at both boundaries or wait for actual completion. For a throughput run synchronize at the batch boundaries and drain at the end. Per-call synchronization can destroy real overlap.

Use [profile_workload.py](../scripts/profile_workload.py) with `--kind cuda` only for an isolated PyTorch CUDA process on one selected device. Allocator peaks exclude other processes and allocations outside PyTorch. Inspect reserved as well as allocated memory. For services use an approved system trace and client observations.

## Select the change

1. Verify inference mode, model lifetime, stable preprocessing, transfer volume, layout conversions, repeated copies and unnecessary host round trips. Reuse models only when request state is isolated. Model evaluation mode and disabled gradients address different behavior. Preserve any intentional training behavior.
2. If launch-bound, group small calls or fuse adjacent memory passes without changing reduction order beyond the contract. If bandwidth-bound, coalesce accesses, avoid intermediate tensors and bound temporary tiles. If compute-bound, profile utilization, register pressure and occupancy before adding complexity.
3. Compare optimized library calls before a custom kernel. For CUDA or Triton, tune tiles and launch parameters on representative shapes, then test held-out shapes. Mask tail loads and stores, select correct reduction identities, check non-contiguous layouts and accumulation dtype. Reset mutated inputs between autotuning trials.
4. For compiled engines, verify shape profiles, unsupported operator fallback, build time and cache keys. A model conversion or reduced precision can change outputs. Treat those as separate candidates with explicit error budgets.
5. Compare empty, singleton, odd, aligned and large inputs, including sizes just around tile boundaries and threshold-sensitive values. Validate the full graph, batch order, per-item results, peak device memory and fallback on unsupported devices.

No target accelerator available? Exercise portable reference checks and document the exact on-target experiment. CPU or mocked results cannot establish GPU speed or memory savings.
