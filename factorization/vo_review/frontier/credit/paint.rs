use std::slice;

// The enclosing C call supplies the valid prefix [0, start) for factor-base arrays,
// W active sieve bytes, and a distinct, read-only tile/A mask.
#[no_mangle]
pub unsafe extern "C" fn paint_small(
    sieve: *mut u8,
    width: usize,
    start: usize,
    primes: *const u32,
    weights: *const u8,
    tiled: *const u8,
    is_a: *const u8,
    first: *const u32,
    second: *const u32,
) {
    let sieve = slice::from_raw_parts_mut(sieve, width);
    let primes = slice::from_raw_parts(primes, start);
    let weights = slice::from_raw_parts(weights, start);
    let tiled = slice::from_raw_parts(tiled, start);
    let is_a = slice::from_raw_parts(is_a, start);
    let first = slice::from_raw_parts(first, start);
    let second = slice::from_raw_parts(second, start);
    for i in 2..start {
        if tiled[i] != 0 || is_a[i] != 0 {
            continue;
        }
        let step = primes[i] as usize;
        for value in sieve.iter_mut().skip(first[i] as usize).step_by(step) {
            *value = value.wrapping_add(weights[i]);
        }
        if second[i] != first[i] {
            for value in sieve.iter_mut().skip(second[i] as usize).step_by(step) {
                *value = value.wrapping_add(weights[i]);
            }
        }
    }
}
