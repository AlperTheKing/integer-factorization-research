//! CRT alignment for the power-of-two coordinate of a quadratic-sieve family.
#![no_std]

/// Find an odd multiple-class representative b+t*a with 0 <= t < 2^e
/// whose low e bits match the chosen root of D modulo 2^(e+1).
#[no_mangle]
pub extern "C" fn dyadic_b_shift(discriminant: u32, b: u32, a: u32, e: u32) -> u32 {
    debug_assert!((2..=4).contains(&e) && a & 1 == 1 && discriminant & 7 == 1);
    let mask = (1u32 << e) - 1;
    let mut root = 1u32;
    for depth in 2..e {
        if ((root * root).wrapping_sub(discriminant) >> (depth + 1)) & 1 != 0 {
            root += 1 << depth;
        }
    }
    // In the unit group modulo 16, a^4 = 1 for every odd residue.
    root.wrapping_sub(b).wrapping_mul(a.wrapping_pow(3)) & mask
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn all_low_words_align() {
        for e in 2..=4 {
            let step = 1u32 << e;
            for d in (1..2 * step).step_by(8) {
                for a in (1..step).step_by(2) {
                    for b in 0..step {
                        let shift = dyadic_b_shift(d, b, a, e);
                        assert!(shift < step);
                        let u = b + shift * a;
                        assert_eq!((u * u) % (2 * step), d);
                        assert_eq!(u % 4, 1);
                    }
                }
            }
        }
    }
}
