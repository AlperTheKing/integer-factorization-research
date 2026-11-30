//! Small, division-free reference for the translated cubic coefficient.
//! All arithmetic that produces a factor takes only N, the cubic and the
//! monic quadratic. Factor labels appear only in the exhaustive tests.

fn middle_polynomial(n: u16, a: i32, b: i32) -> Vec<i64> {
    assert!(n >= 3 && n % 2 == 1);
    let modulus = i64::from(n);
    let k = usize::from(n / 2);
    let cubic = [i64::from(b), i64::from(a), 0, 1].map(|x| x.rem_euclid(modulus));
    let mut power = vec![1];
    for _ in 0..k {
        let mut product = vec![0; power.len() + 3];
        for (j, &c) in cubic.iter().enumerate().filter(|(_, c)| **c != 0) {
            for (i, &v) in power.iter().enumerate() {
                product[i + j] = (product[i + j] + v * c) % modulus;
            }
        }
        power = product;
    }
    // Coefficients of (1-X)^(-2k-1), via successive prefix sums.
    // This computes binom(2k+i,i) modulo N without dividing by nonunits.
    let mut weights = vec![0; k + 1];
    weights[0] = 1;
    for _ in 0..2 * k + 1 {
        for i in 1..=k {
            weights[i] = (weights[i] + weights[i - 1]) % modulus;
        }
    }
    weights
        .iter()
        .zip(&power[2 * k..])
        .map(|(w, c)| w * c % modulus)
        .collect()
}

// Horner's rule with T² = -u1*T-u0, returning constant and linear terms.
fn remainder(h: &[i64], n: u16, u0: i32, u1: i32) -> [i64; 2] {
    let modulus = i64::from(n);
    let u0 = i64::from(u0).rem_euclid(modulus);
    let u1 = i64::from(u1).rem_euclid(modulus);
    h.iter().rev().fold([0, 0], |[a, b], &c| {
        [
            (c - u0 * b).rem_euclid(modulus),
            (a - u1 * b).rem_euclid(modulus),
        ]
    })
}

fn gcd(mut a: i64, mut b: i64) -> i64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn common_divisor(n: u16, rem: [i64; 2]) -> i64 {
    gcd(gcd(i64::from(n), rem[0]), rem[1])
}

fn main() {
    let n = 95;
    let h = middle_polynomial(n, 2, 0);
    let r = remainder(&h, n, -2, 0);
    println!(
        "N={n}  U=T²−2  remainder={}+{}T  gcd={}",
        r[0],
        r[1],
        common_divisor(n, r)
    );
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn scalar_obstruction_and_quadratic_escape() {
        let h = middle_polynomial(95, 2, 0);
        let scalar = |t: i64| h.iter().rev().fold(0i64, |v, &c| (v * t + c) % 95);
        assert!((0..95).all(|t| scalar(t) == 0));
        assert_eq!(common_divisor(95, remainder(&h, 95, -2, 0)), 19);
        let mut hits = 0;
        for u0 in 0..5 {
            for u1 in 0..5 {
                hits += u32::from(common_divisor(95, remainder(&h, 95, u0, u1)) == 19);
            }
        }
        // H_19(T) mod 5 = T^5 - T. All and only irreducible quadratics work.
        assert_eq!(hits, 10);
    }

    #[test]
    fn exhaustive_quadratic_bound_for_two_cm_curves() {
        let primes = [5u16, 7, 11, 13, 17, 19, 23, 29, 31];
        let mut curves = 0;
        let mut quadratics = 0;
        let mut hits = 0;
        for (a, b, period) in [(-1, 0, 4), (0, 1, 3)] {
            for &p in primes.iter().filter(|&&p| p % period == period - 1) {
                for &q in primes.iter().filter(|&&q| q % period == 1) {
                    if p * q > 500 || p >= 4 * q || q >= 4 * p {
                        continue;
                    }
                    let n = p * q;
                    let h = middle_polynomial(n, a, b);
                    let mut successes = 0;
                    for u0 in 0..i32::from(q) {
                        for u1 in 0..i32::from(q) {
                            let d = common_divisor(n, remainder(&h, n, u0, u1));
                            assert!(d == i64::from(p) || d == i64::from(n));
                            successes += usize::from(d == i64::from(p));
                        }
                    }
                    let degree_bound = (p - 1) / 2;
                    let guaranteed = (q * (q - 1) / 2).saturating_sub(degree_bound / 2);
                    assert!(successes >= usize::from(guaranteed));
                    curves += 1;
                    quadratics += usize::from(q * q);
                    hits += successes;
                }
            }
        }
        assert!(curves > 0);
        println!("{curves} curve/input pairs, {quadratics} quadratic residues, {hits} proper gcds");
    }
}
