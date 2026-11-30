#![no_std]
//! One factor-base traversal scores both signed halves of the same polynomial.

#[inline(always)]
unsafe fn subtract(bytes: *mut u8, at: usize, weight: u8) {
    let byte = bytes.add(at);
    *byte = (*byte).wrapping_sub(weight);
}

/// Both buffers have width + 64 initialized bytes. Entries in [begin,end)
/// have 0 <= root < prime, excludes primes of the leading coefficient.
#[no_mangle]
pub unsafe extern "C" fn paired_mark(
    positive: *mut u8, negative: *mut u8, width: usize, primes: *const u32,
    logs: *const u8, first: *const i32, second: *const i32, begin: usize, end: usize,
) {
    let mut i = begin;
    while i < end {
        // Consecutive sorted primes share floor(width/p). These common hits
        // never cross the end of either half and need no per-hit bound test.
        let first_prime = *primes.add(i) as usize;
        if first_prime == 0 {
            // The factor-base constructor supplies increasing primes >= 2.
            return;
        }
        let hits = width / first_prime;
        let largest = if hits == 0 { usize::MAX } else { width / hits };
        while i < end && (*primes.add(i) as usize) <= largest {
            let p = *primes.add(i) as usize;
            let w = *logs.add(i);
            let mut a = *first.add(i) as usize;
            let mut b = *second.add(i) as usize;
            let mut c = p - 1 - a;
            let mut d = p - 1 - b;
            for _ in 0..hits {
                subtract(positive, a, w);
                subtract(positive, b, w);
                subtract(negative, c, w);
                subtract(negative, d, w);
                a += p;
                b += p;
                c += p;
                d += p;
            }
            let spill = width + (p & 31);
            subtract(positive, if a < width { a } else { spill }, w);
            subtract(positive, if b < width { b } else { spill+32 }, w);
            subtract(negative, if c < width { c } else { spill }, w);
            subtract(negative, if d < width { d } else { spill+32 }, w);
            i += 1;
        }
    }
}
