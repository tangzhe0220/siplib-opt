# Reduce work before adding workers

## Select the experiment

Count operations and bytes for a real input. Vary one dimension at a time. Record initialization, query count, output size and sparsity. Doubling a dimension of a 3-D grid multiplies total work by eight when all three axes double. A time curve alone does not prove complexity.

| Symptom | Candidate | Counterexample to test |
| --- | --- | --- |
| Repeated scan per key | Single pass index with first occurrence or ordered buckets | Duplicates, invalidation cost, memory proportional to distinct keys |
| Dense pairwise distances | Spatial index, sorted sweep, or bounded tiles with an incremental best | Ties, high dimensions, original index order, tiny batches |
| Recomputing windows | Rolling state, prefix sums or deduplicate identical windows | Overflow, floating cancellation, first and last windows, state across calls |
| Processing a mostly empty volume | Active box with a dependency halo or sparse frontier | Disconnected foreground, full-volume case, propagation beyond the halo |
| Repeated preprocessing | Reuse within one request keyed by all effective inputs | Writable views, configuration changes, concurrent consumers |
| Frequent large allocations | Block operations, preallocate, reuse scratch storage | Return values aliasing scratch space, shape changes, concurrency |

A switch from `Q·N` scans to an index has build cost `B` and per-query cost `I`. If one scan costs `S`, test both sides of `Q > B/(S-I)` when `S > I`. Include invalidation and index construction at their true frequency. Preserve tie policy explicitly, including earlier original indices for equal candidates.

## Python and numerical code

- Separate Python frame time from native library calls. High cumulative time can belong to a wrapper. Trace call counts, self time and the actual callee before rewriting it.
- Build a byte budget for inputs, outputs, casts, contiguity repairs and temporaries. Broadcasting two clouds of `N` and `M` points to `N × M × 3` often trades a loop for a memory failure. Reduce by blocks and keep only needed indices.
- Check existing primitives and compiled kernels first. For dense integer counts, bound the maximum key before allocating bins. For sparse IDs compare compact remapping or hashing. Check negative labels and integer overflow.
- Inspect array strides, dtype promotion, hidden copies from advanced indexing, and views retaining large parents. Use `out=` only with valid casting and aliasing. Prove read-only lifetimes before dropping a copy.
- For JIT, measure compilation separately, then steady state under real shapes. Avoid reassociation and fast math unless allowed by the numerical contract. Check BLAS or native pool sizes before introducing Python workers.
- A change from an ordered reduction to a parallel one can move a decision across a threshold. Compare downstream outputs too. Bound caches by bytes and lifetime, invalidate on model or parameter changes, and avoid sharing mutable results.

Keep the winning solution small. Prefer an existing well-tested primitive at comparable performance. Remove dead experiments and instrumentation that is inappropriate for the normal path.
