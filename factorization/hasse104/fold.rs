//! Exponent-folding control for the public 72–104-bit semiprime panel.
//! Fold in x at a fixed integer translation c. The residue class of x^(N−1)
//! also receives coefficients of other powers differing by multiples of m.
//! This measures a different quantity from the exact Hasse coefficient.
//! Two saturations have elementary explanations. At m=1, sign=−1 evaluates
//! x³−x at c−1, a root for both shifts. At c=2 modulo X²+1 the same
//! translated cubic equals 10X, so its constant coefficient after powering
//! vanishes for N ≡ 3 (mod 4).
//!
//! From the repository root:
//! rustc --edition=2021 -O factorization/hasse104/fold.rs -o /tmp/hasse-fold
//! /tmp/hasse-fold < factorization/reference104/replication-inputs.tsv
//! rustc --edition=2021 -O --test factorization/hasse104/fold.rs -o /tmp/fold-test
//! /tmp/fold-test fold_tests --test-threads=1

#[allow(dead_code)]
#[path = "../rust104/src/curve.rs"]
mod curve;

use curve::{gcd, Ring};
use std::io::{self, BufRead};

const CURVES: [(&str, i128, i128); 2] = [("x^3-x", -1, 0), ("x^3+1", 0, 1)];
const DEGREES: [usize; 5] = [1, 2, 4, 8, 16];

fn negate(value: u128, modulus: u128) -> u128 {
    if value == 0 {
        0
    } else {
        modulus - value
    }
}

fn multiply(left: &[u128], right: &[u128], ring: &Ring, n: u128, sign: i8) -> Vec<u128> {
    let m = left.len();
    let mut result = vec![0; m];
    for (i, &a) in left.iter().enumerate() {
        for (j, &b) in right.iter().enumerate() {
            let degree = i + j;
            let mut term = ring.mul(a, b);
            if degree >= m && sign < 0 {
                term = negate(term, n);
            }
            let slot = degree % m;
            result[slot] = ring.add(result[slot], term);
        }
    }
    result
}

// Only n and the predeclared curve/folding parameters enter the calculation.
fn folded_coefficient(n: u128, a: i128, b: i128, c: i128, m: usize, sign: i8) -> u128 {
    let ring = Ring::new(n).expect("expected odd modulus in [3,2^104)");
    assert!(DEGREES.contains(&m) && matches!(sign, -1 | 1));
    let cubic = [c * c * c + a * c + b, 3 * c * c + a, 3 * c, 1];
    let mut base = vec![0; m];
    for (i, &t) in cubic.iter().enumerate() {
        let coefficient = if sign < 0 && (i / m) % 2 == 1 { -t } else { t };
        base[i % m] = ring.add(base[i % m], ring.signed(coefficient));
    }
    let mut result = vec![0; m];
    result[0] = ring.signed(1);
    let mut exponent = (n - 1) / 2;
    while exponent > 0 {
        if exponent % 2 == 1 {
            result = multiply(&result, &base, &ring, n, sign);
        }
        exponent >>= 1;
        if exponent != 0 {
            base = multiply(&base, &base, &ring, n, sign);
        }
    }
    let slot = ((n - 1) % m as u128) as usize;
    ring.mul(result[slot], 1) // Decode the Montgomery residue.
}

fn main() {
    let mut lines = io::stdin().lock().lines();
    let header = lines.next().expect("missing panel header").unwrap();
    assert_eq!(header, "seed\tid\tbits\tn_hex\tp_hex\tq_hex");
    let mut inputs = Vec::new();
    for line in lines {
        let line = line.unwrap();
        let mut fields = line.split('\t');
        let seed: u32 = fields.next().unwrap().parse().unwrap();
        let id: usize = fields.next().unwrap().parse().unwrap();
        let bits: u32 = fields.next().unwrap().parse().unwrap();
        let n = u128::from_str_radix(fields.next().unwrap(), 16).unwrap();
        assert_eq!(bits, 128 - n.leading_zeros());
        inputs.push((seed, id, bits, n));
    }
    assert_eq!(inputs.len(), 132);
    for seed in [107041, 107053] {
        for bits in 72..=104 {
            assert_eq!(
                inputs.iter().filter(|x| x.0 == seed && x.2 == bits).count(),
                2
            );
        }
    }
    println!("curve\tshift\tm\tsign\tinputs\tmin_bits\tmax_bits\tgcd_one\tgcd_proper\tgcd_N\tproper_cases_seed_id_bits_divisor_decimal");
    for (name, a, b) in CURVES {
        for c in [1, 2] {
            for m in DEGREES {
                for sign in [-1, 1] {
                    let (mut one, mut whole) = (0, 0);
                    let mut hits = Vec::new();
                    for &(seed, id, bits, n) in &inputs {
                        let h = folded_coefficient(n, a, b, c, m, sign);
                        let d = gcd(n, h);
                        if d == 1 {
                            one += 1;
                        } else if d == n {
                            whole += 1;
                        } else {
                            assert_eq!(n % d, 0);
                            hits.push(format!("{seed}/{id}/{bits}/{d}"));
                        }
                    }
                    println!(
                        "{name}\t{c}\t{m}\t{sign}\t132\t72\t104\t{one}\t{}\t{whole}\t{}",
                        hits.len(),
                        if hits.is_empty() {
                            "-".into()
                        } else {
                            hits.join(",")
                        }
                    );
                }
            }
        }
    }
}

#[cfg(test)]
mod fold_tests {
    use super::*;

    // Expand fully over ordinary residues, then fold the final coefficients.
    // This reference uses neither Montgomery arithmetic nor quotient-ring powers.
    #[test]
    fn folded_power_matches_full_expansion() {
        for n in (3i128..=101).step_by(2) {
            for (_, a, b) in CURVES {
                for c in [1i128, 2] {
                    let cubic = [c.pow(3) + a * c + b, 3 * c.pow(2) + a, 3 * c, 1];
                    let mut full = vec![1];
                    for _ in 0..(n - 1) / 2 {
                        let mut next = vec![0; full.len() + 3];
                        for (i, &v) in full.iter().enumerate() {
                            for (j, w) in cubic.iter().enumerate() {
                                next[i + j] = (next[i + j] + v * w).rem_euclid(n);
                            }
                        }
                        full = next;
                    }
                    for m in DEGREES {
                        let slot = (n as usize - 1) % m;
                        for sign in [-1, 1] {
                            let mut expected = 0;
                            for (j, &v) in full.iter().skip(slot).step_by(m).enumerate() {
                                expected += if sign < 0 && j % 2 == 1 { -v } else { v };
                            }
                            assert_eq!(
                                folded_coefficient(n as u128, a, b, c, m, sign),
                                expected.rem_euclid(n) as u128,
                                "n={n} a={a} b={b} c={c} m={m} sign={sign}"
                            );
                        }
                    }
                }
            }
        }
    }
}
