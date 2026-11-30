// Correction for exact division by a non-smooth cofactor in a matched SIQS pair.
// The caller supplies residues in [0,r), with 2 <= r <= 15,000,000.
#[no_mangle]
pub extern "C" fn tifa_lift_correction(r: u32, n_mod_r: u32, z_mod_r: u32) -> u32 {
    if r < 2 {
        return r;
    }
    let modulus = i64::from(r);
    let (mut a, mut b) = (r, n_mod_r);
    let (mut previous, mut current) = (0i64, 1i64);
    while b != 0 {
        let q = a / b;
        (a, b) = (b, a - q * b);
        (previous, current) = (current, previous - i64::from(q) * current);
    }
    if a != 1 {
        return r;
    }
    (-previous * i64::from(z_mod_r)).rem_euclid(modulus) as u32
}

#[cfg(test)]
mod tests {
    use super::tifa_lift_correction;

    #[test]
    fn all_small_cofactors_including_nonunits() {
        for r in 2..=90 {
            for n in 0..r {
                let invertible = (0..r).any(|i| n * i % r == 1);
                for z in 0..r {
                    let t = tifa_lift_correction(r, n, z);
                    if invertible {
                        assert!(t < r);
                        assert_eq!((z + t * n) % r, 0);
                    } else {
                        assert_eq!(t, r);
                    }
                }
            }
        }
    }
}
