//! Enumerate every integer solution of t^d - s^d = k*n in the certified
//! small-multiplier regime. The input includes the claimed balance bound q<=4p.
use std::io::{self, BufRead};

const MODULI: [usize; 6] = [64, 63, 65, 11, 23, 29];

// ((z+g)^d - (z-g)^d)/(2g) in nonnegative, even powers, z = |t+s|.
// Saturation lies strictly above every target in the accepted input range.
fn polynomial(z: u128, g: u128, d: u32) -> u128 {
    let x = z.saturating_mul(z);
    let y = g * g;
    match d {
        3 => 3u128.saturating_mul(x).saturating_add(y),
        5 => 5u128
            .saturating_mul(x)
            .saturating_add(10 * y)
            .saturating_mul(x)
            .saturating_add(y * y),
        7 => 7u128
            .saturating_mul(x)
            .saturating_add(35 * y)
            .saturating_mul(x)
            .saturating_add(21 * y * y)
            .saturating_mul(x)
            .saturating_add(y * y * y),
        _ => unreachable!(),
    }
}

struct Filter {
    modulus: usize,
    // Target = m*n*2^(d-1). Mask m residues once per gap and modulus.
    z_values: Vec<u128>,
}

impl Filter {
    fn new(modulus: usize, d: u32) -> Self {
        let z_values = (0..modulus)
            .map(|g| {
                let mut mask = 0;
                for z in 0..modulus {
                    // An even modulus also determines the parity of z and g.
                    if modulus % 2 == 0 && (z ^ g) & 1 != 0 {
                        continue;
                    }
                    let v = polynomial(z as u128, g as u128, d) % modulus as u128;
                    mask |= 1u128 << v;
                }
                mask
            })
            .collect();
        Filter { modulus, z_values }
    }
}

fn root(target: u128, g: u128, d: u32) -> Option<u128> {
    if d == 3 {
        let t = target.checked_sub(g * g)?;
        if t % 3 != 0 {
            return None;
        }
        let z = (t / 3).isqrt();
        return (3 * z * z == t).then_some(z);
    }
    // polynomial is strictly increasing on z>=0. Its leading coefficient is d.
    let bits = u128::BITS - target.leading_zeros();
    let mut hi = 1u128 << bits.div_ceil(d - 1);
    let mut lo = 0;
    while lo < hi {
        let mid = (lo + hi) / 2;
        if polynomial(mid, g, d) < target {
            lo = mid + 1
        } else {
            hi = mid
        }
    }
    (polynomial(lo, g, d) == target).then_some(lo)
}

fn min_gap(g: u128, d: u32) -> u128 {
    (g / 2)
        .saturating_pow(d)
        .saturating_add(g.div_ceil(2).saturating_pow(d))
}

fn solutions<F: FnMut(usize, usize, u128)>(
    n: u128,
    kmax: usize,
    d: u32,
    filters: &[Filter],
    mut emit: F,
) -> (usize, usize) {
    assert!(n > 1 && n < 1u128 << 104 && (1..=4096).contains(&kmax));
    let mut least_odd = n.isqrt() / 2 + 1;
    if least_odd % 2 == 0 {
        least_odd += 1;
    }
    assert!(
        min_gap(least_odd, d) > n * kmax as u128,
        "balance alone does not certify all gaps coprime"
    );
    let base = n << (d - 1);
    let scaled: Vec<_> = filters
        .iter()
        .map(|f| (base % f.modulus as u128) as usize)
        .collect();
    let mut pairs = 0;
    let mut surviving = 0;
    for g in 1..=kmax {
        let masks: Vec<_> = filters.iter().map(|f| f.z_values[g % f.modulus]).collect();
        for m in 1..=kmax / g {
            pairs += 1;
            if filters.iter().enumerate().any(|(i, f)| {
                let bit = (m * scaled[i]) % f.modulus;
                masks[i] & (1u128 << bit) == 0
            }) {
                continue;
            }
            surviving += 1;
            if let Some(z) = root(base * m as u128, g as u128, d) {
                if (z ^ g as u128) & 1 == 0 {
                    emit(g * m, g, z);
                }
            }
        }
    }
    (pairs, surviving)
}

fn main() {
    let stdin = io::stdin();
    let mut lines = stdin.lock().lines();
    let header = lines.next().unwrap().unwrap();
    assert_eq!(header, "seed\tid\tbits\tn_hex\tp_hex\tq_hex");
    let filters: Vec<_> = [3, 5, 7].map(|d| MODULI.map(|m| Filter::new(m, d))).into();
    println!("n_hex\tdegree\tk_max\tgap_multiplier_pairs\tpassed_moduli\tinteger_solutions");
    for line in lines {
        let line = line.unwrap();
        let r: Vec<_> = line.split('\t').collect();
        let n = u128::from_str_radix(r[3], 16).unwrap();
        let p = u128::from_str_radix(r[4], 16).unwrap();
        let q = u128::from_str_radix(r[5], 16).unwrap();
        // Verify the public input class. The search receives only n and kmax.
        assert!(
            p % 2 == 1
                && q % 2 == 1
                && p < q
                && p.checked_mul(q) == Some(n)
                && q <= p.saturating_mul(4)
        );
        for (d, fs) in [3, 5, 7].into_iter().zip(&filters) {
            let mut hits = 0;
            let (pairs, surviving) = solutions(n, 4096, d, fs, |k, g, z| {
                hits += if z == 0 { 1 } else { 2 };
                eprintln!("solution {n:x} d={d} k={k} t-s={g} |t+s|={z}");
            });
            println!("{n:x}\t{d}\t4096\t{pairs}\t{surviving}\t{hits}");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_modular_filter_and_monotone_inverse() {
        for d in [3, 5, 7] {
            let fs = MODULI.map(|m| Filter::new(m, d));
            for s in -15i128..18 {
                for g in 1i128..10 {
                    let t = s + g;
                    let diff = (t.pow(d) - s.pow(d)) as u128;
                    let target = (diff << (d - 1)) / g as u128;
                    let z = (t + s).unsigned_abs();
                    assert_eq!(polynomial(z, g as u128, d), target);
                    assert_eq!(root(target, g as u128, d), Some(z));
                    for f in &fs {
                        assert_ne!(
                            f.z_values[g as usize % f.modulus]
                                & (1u128 << (target % f.modulus as u128)),
                            0
                        );
                    }
                }
            }
            // Known positive for k=1, delta=1. n need not be prime for the identity.
            let t = 1000u128;
            let n = t.pow(d) - (t - 1).pow(d);
            let mut seen = vec![];
            solutions(n, 1, d, &fs, |k, g, z| seen.push((k, g, z)));
            assert_eq!(seen, [(1, 1, 2 * t - 1)]);
        }
    }
}
