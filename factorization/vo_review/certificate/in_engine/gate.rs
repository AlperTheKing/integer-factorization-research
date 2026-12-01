//! Checked post-strip gate for the hash-pinned, single-worker VO208 adapter.
use std::slice;

const LEVELS: usize = 255;

// Writes a capacity-at-most DP using the actual prime as its integer upper bound.
// All primes >= start are included. Including unsieved A primes only enlarges the bound.
#[no_mangle]
pub unsafe extern "C" fn cert_prepare(
    raw_primes: *const u32,
    raw_weights: *const u8,
    count: usize,
    start: usize,
    raw_dp: *mut u128,
) {
    let primes = slice::from_raw_parts(raw_primes, count);
    let weights = slice::from_raw_parts(raw_weights, count);
    let dp = slice::from_raw_parts_mut(raw_dp, LEVELS);
    dp.fill(1);
    for (&p, &w) in primes[start..].iter().zip(&weights[start..]) {
        let w = usize::from(w);
        for budget in (w..LEVELS).rev() {
            dp[budget] = dp[budget].max(dp[budget - w].saturating_mul(u128::from(p)));
        }
    }
}

// Result 0 certifies a reject. Every other result keeps the upstream candidate.
#[no_mangle]
pub unsafe extern "C" fn cert_decide(
    hi: u64,
    lo: u64,
    limit: u64,
    raw_primes: *const u32,
    raw_weights: *const u8,
    raw_is_a: *const u8,
    count: usize,
    start: usize,
    raw_dp: *const u128,
) -> u32 {
    let q = (u128::from(hi) << 64) | u128::from(lo);
    let primes = slice::from_raw_parts(raw_primes, count);
    let weights = slice::from_raw_parts(raw_weights, count);
    let is_a = slice::from_raw_parts(raw_is_a, count);
    let dp = slice::from_raw_parts(raw_dp, LEVELS);
    let mut score = 0usize;
    // Slot zero is a sentinel, slot one is 2. Scan small primes as a defensive
    // check of the post-strip invariant. Test the score independently of the sieve.
    for i in 1..count {
        let p = u128::from(primes[i]);
        if q % p != 0 {
            continue;
        }
        if i < start || is_a[i] != 0 {
            return 1;
        }
        if q % (p * p) == 0 {
            return 2;
        }
        score += usize::from(weights[i]);
    }
    if score >= LEVELS || dp[score] == u128::MAX {
        return 3;
    }
    // A fully stripped cofactor is at least ceil(q/dp[score]).
    if dp[score] < q.div_ceil(u128::from(limit)) {
        0
    } else {
        4
    }
}
