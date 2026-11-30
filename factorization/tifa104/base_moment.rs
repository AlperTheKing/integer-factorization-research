//! Finite factor-base moment for a single SIQS multiplier decision.
#![no_std]
include!(concat!(env!("MOMENT_TABLE_DIR"), "/moment_table.rs"));

// Binary Jacobi symbol. The denominator is an odd prime.
fn symbol(mut a: u32, mut p: u32) -> i32 {
    let mut sign = 1;
    while a != 0 {
        let twos = a.trailing_zeros();
        a >>= twos;
        if twos & 1 != 0 && matches!(p & 7, 3 | 5) {
            sign = -sign;
        }
        if a & p & 3 == 3 {
            sign = -sign;
        }
        let Some(remainder) = p.checked_rem(a) else { return 0; };
        (a, p) = (remainder, a);
    }
    if p == 1 { sign } else { 0 }
}

#[no_mangle]
pub unsafe extern "C" fn tifa_base_moment(
    hi: u64, lo: u64, size: u32, known: *const i8, nknown: u32,
) -> u32 {
    if !(97..=240).contains(&size) || known.is_null() || nknown < 2 || nknown > 300 {
        return 0;
    }
    let known = unsafe { core::slice::from_raw_parts(known, nknown as usize) };
    let allowed = ALLOWED[(lo as usize & 7) / 2];
    let mut active = allowed;
    let mut left = [size - 1; 64]; // the native first entry is 2
    let mut scores = PENALTY;
    for (index, &(p, positive, zero, split_weight, ramified_weight, radix)) in PRIMES.iter().enumerate() {
        if p < 3 { return 0; }
        let chi = if index + 1 < known.len() {
            i32::from(known[index + 1])
        } else {
            let modulus = u64::from(p);
            let r = ((hi % modulus) * u64::from(radix) + lo % modulus) % modulus;
            symbol(r as u32, p)
        };
        if chi == 0 { return 0; }
        let split = if chi == 1 { positive } else { !(positive | zero) };
        let mut hits = active & (split | zero);
        while hits != 0 {
            let j = (hits.trailing_zeros() as usize) & 63;
            let bit = 1u64 << j;
            hits &= hits - 1;
            scores[j] += if zero & bit == 0 { split_weight } else { ramified_weight };
            left[j] -= 1;
            if left[j] == 0 {
                active &= !bit;
            }
        }
        if active == 0 {
            let mut pool = allowed;
            let mut best = (pool.trailing_zeros() as usize) & 63;
            while pool != 0 {
                let j = (pool.trailing_zeros() as usize) & 63;
                if scores[j] > scores[best] { best = j; }
                pool &= pool - 1;
            }
            return 2 * best as u32 + 1;
        }
    }
    0 // a base exceeds the fixed table; use the ordinary chooser
}
