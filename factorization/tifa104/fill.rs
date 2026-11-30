//! Fixed-width, one-chunk scalar SIQS sieve. All counts are per sieve context.
const MAX_BASE: usize = 256;

/// `counts` and `primes` are distinct count-element arrays of 32-bit words;
/// all primes are positive. The C caller provides the trailing allocation.
#[no_mangle]
pub unsafe extern "C" fn tifa_fill_counts(
    counts: *mut u32,
    primes: *const u32,
    count: u32,
    width: u32,
) {
    debug_assert!(count as usize <= MAX_BASE);
    for i in 0..count as usize {
        let prime = std::num::NonZeroU32::new_unchecked(*primes.add(i));
        *counts.add(i) = width / prime;
    }
}

#[inline(always)]
unsafe fn subtract(bytes: *mut u8, at: usize, log: u8) {
    let v = bytes.add(at);
    *v = (*v).wrapping_sub(log);
}

/// Scores occupy `width` bytes plus TIFA's existing slack. Misses from the
/// final conditional hit may write the first slack byte, which is never read
/// by the scanner. Each active positive factor-base root is strictly below p.
#[no_mangle]
pub unsafe extern "C" fn tifa_rust_fill_single(
    bytes: *mut u8,
    width: u32,
    primes: *const u32,
    logs: *const u8,
    roots1: *const i32,
    roots2: *const i32,
    counts: *const u32,
    count: u32,
    first: u32,
    avoid: *const u32,
    navoid: u32,
) {
    let width = width as usize;
    let mut from = first;
    for k in 0..=navoid {
        let to = if k == navoid {
            count
        } else {
            (*avoid.add(k as usize)).min(count)
        };
        for i in from as usize..to as usize {
            let step = *primes.add(i) as usize;
            let log = *logs.add(i);
            let mut m = *counts.add(i);
            let mut x = *roots1.add(i) as usize;
            let mut y = *roots2.add(i) as usize;
            while m >= 4 {
                subtract(bytes, x, log);
                subtract(bytes, y, log);
                subtract(bytes, x + step, log);
                subtract(bytes, y + step, log);
                subtract(bytes, x + 2 * step, log);
                subtract(bytes, y + 2 * step, log);
                subtract(bytes, x + 3 * step, log);
                subtract(bytes, y + 3 * step, log);
                x += 4 * step;
                y += 4 * step;
                m -= 4;
            }
            if m & 2 != 0 {
                subtract(bytes, x, log);
                subtract(bytes, y, log);
                subtract(bytes, x + step, log);
                subtract(bytes, y + step, log);
                x += 2 * step;
                y += 2 * step;
            }
            if m & 1 != 0 {
                subtract(bytes, x, log);
                subtract(bytes, y, log);
                x += step;
                y += step;
            }
            subtract(bytes, x.min(width), log);
            subtract(bytes, y.min(width), log);
        }
        from = from.max(to + 1);
    }
}
