# Native kernels and selective dispatch

## Decide whether to port

Profile an optimized build. A long call from Python into a compiled library may already spend nearly all time in native code. Compare a better algorithm, fewer calls and a batched boundary first. Estimate total call cost including preparation, conversion, allocation, transfers, execution and result ownership.

Use the project's existing ABI and build system if suitable. Start with one side-effect-free unit. Define a scalar reference, supported shapes, layout, dtype and errors. Write the reference checks before the optimized implementation. A Rust or C++ toolchain in an experiment does not authorize shipping a new dependency.

## Keep the boundary explicit

- Rust with PyO3 or a C ABI and C++ bindings must agree on strides, byte order, element width, alignment, lifetimes and who frees each allocation. Validate lengths with checked multiplication. Handle empty inputs before pointer arithmetic. Reject or copy unsupported views explicitly.
- Keep buffer owners alive across calls. Release interpreter locks only around work independent of Python objects, while preserving ownership and excluding writers. Map errors at the boundary. Do not unwind through a foreign ABI.
- Keep a portable implementation for unsupported machines. Select SIMD features at runtime where the deployment fleet varies. Exercise scalar tails at vector width minus one, equal and plus one. Test non-unit strides, misalignment, noncanonical truth values and boundary padding.
- Build production-equivalent optimized binaries. Verify the loaded artifact, compiler, ABI and CPU features. Test deterministic tie-breaking across compilers and thread counts. Avoid host-only instructions in portable releases.

## Prove behavior and speed separately

1. Replay permitted small inputs against both implementations, including malformed inputs, non-contiguous views, boundary conditions and randomized seeds. Compare output, mutation, error semantics and repeated calls. Minimize each mismatch into a regression fixture.
2. Force the candidate in a validation build. Fail that check on silent fallback. Separately test ordinary dispatch, missing libraries, ABI mismatch and errors. Retain required failures for mandatory components. Never mask a corrupt output by retrying silently.
3. Sweep input size, density, footprint, mask presence, dtype and thread budget. Time both full calls and the kernel. Keep raw samples per cell. A large unmasked win can hide a regression on a small masked workload.
4. Enable a specialized path only for measured winning regions. Confirm with held-out cases around each crossover. If curves cross repeatedly, a single threshold is unsafe. Prefer a conservative rule or keep the existing path. Record hit and fallback counts in diagnostics.
5. Recheck the selected policy after compiler, library, hardware or thread changes. Re-run the real caller. For risky changes, compare both implementations on an isolated offline replay and provide a way to select the known-good implementation.

For morphology, include empty, dense, checkerboard and border-touching inputs. A full scan after each iteration can lose to a frontier of changed voxels even with SIMD. Confirm that an apparently cheaper region does not drop a connection that can propagate arbitrarily far.
