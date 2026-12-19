# Spatial and numerical invariants

Use synthetic phantoms and authorized local cases. Compare physical space before array values. A good overlap score cannot establish geometry or topology equivalence. Keep raw images, identifiers and per-case records out of shared reports.

## Freeze what each output means

| Output | Required checks |
| --- | --- |
| Volume | Axis order, shape, spacing, origin, direction or affine, units, dtype, scaling, orientation and voxel-center convention |
| Mask | Exact discrete labels at every voxel, background semantics, component counts under the specified connectivity, holes, boundary contacts |
| Centerline or graph | Roots, side assignment, branch links and direction, point-to-field correspondence, deterministic equal-cost paths, endpoint ordering |
| Surface | Frame, orientation, indices, connectivity and attributes. If reordering is explicitly permitted, align correspondence before comparing |
| Continuous fields | Names, shapes, units, finite values, approved field-specific tolerances and downstream threshold decisions |

For a regular grid, an index maps to `origin + direction @ (spacing * index)` in the physical axis order. A memory order such as `[z,y,x]` can differ from the coordinate order. Test a known off-center landmark with anisotropic spacing and an oblique direction. After cropping, verify the shifted origin and the mapping back to the original grid.

## Design small adversarial fixtures

- Empty and single-voxel masks, a thin diagonal bridge, touching labels, split branches, holes, isolated islands, an object cut by each image face and a mirrored asymmetric landmark.
- Duplicate points, tied routes, zero-length segments, repeated cell splits, an empty side, a fractional threshold just above and below a decision boundary.
- Interpolation at corners and half voxels, out-of-bounds fill, signed intensities, non-unit scale and offsets. Keep label interpolation discrete. Include halo size for every dependent pass and convert physical radii per axis.
- Compare the end product when optimizing an intermediate stage. Cached centerlines or sampled fields may become invalid after geometry changes. Check cache invalidation across requests.

Use the project's readers for formats with geometry or graph metadata. The bundled [comparator](../scripts/compare.py) checks normalized data only. For a trusted adapter, return a dictionary containing geometry, label arrays, topology, and separately named continuous fields. Do not apply a single tolerance to a packed array mixing IDs with measurements. If the baseline itself varies, isolate the source and establish allowed variation before changing the acceptance rule.
