//! Count contiguous nonzero runs. Build as an optimized C-compatible library.

/// # Safety
/// For nonzero length, ptr must point to len initialized bytes in a single
/// live allocation of at most isize::MAX bytes, immutable throughout this call.
#[no_mangle]
pub unsafe extern "C" fn count_runs(ptr: *const u8, len: usize) -> usize {
    if len == 0 {
        return 0;
    }
    let data = unsafe { std::slice::from_raw_parts(ptr, len) };
    let mut runs = 0;
    let mut inside = false;
    for &value in data {
        let active = value != 0;
        runs += usize::from(active && !inside);
        inside = active;
    }
    runs
}
