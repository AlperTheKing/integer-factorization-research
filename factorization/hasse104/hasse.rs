//! Exact small-input experiment for the translated curve y² = (x+c)³ − (x+c).
//!
//! Write h_m(c) = [x^(m−1)] ((x+c)³−(x+c))^((m−1)/2), for odd m.
//! For N = pq with distinct odd primes, h_N(c) ≡ h_p(c) h_q(c) mod N.
//! Indeed, modulo p the exponent splits as (p−1)/2 + p(q−1)/2.
//! In the first power of the cubic only degree p−1 can be congruent to p−1
//! modulo p, since its degree is 3(p−1)/2. Frobenius gives the identity
//! modulo p for each integer c; exchanging p and q finishes the proof.
//!
//! At r prime, translating the cubic leaves h_r(c) unchanged modulo r:
//! every higher coefficient of degree j, r ≤ j ≤ 3(r−1)/2, is multiplied
//! by binom(j,r−1), which vanishes modulo r. In the unshifted cubic,
//! h_r(0) is zero for r ≡ 3 (mod 4) and a signed nonzero binomial
//! binom((r−1)/2,(r−1)/4) modulo r for r ≡ 1 (mod 4).
//!
//! Suppose p ≡ 3, q ≡ 1 (mod 4), and put k=(p−1)/2. The gcd returns p
//! precisely when h_p(c) is nonzero modulo q. If k<q then h_p(c), a
//! polynomial of degree at most k, has nonzero linear coefficient modulo q:
//! it is ±p binom(k,(k+1)/2). Thus at most k residues c modulo q fail,
//! and uniform c modulo N succeeds with probability at least 1−k/q.
//! This file computes the actual coefficient with work growing with N.

// Unsigned base-2^32 limbs for exact binomial coefficients in the expansion.
struct Natural(Vec<u32>);

impl Natural {
    fn mul_div(&mut self, multiplier: u32, divisor: u32) {
        let mut carry = 0u64;
        for limb in &mut self.0 {
            let t = u64::from(*limb) * u64::from(multiplier) + carry;
            *limb = t as u32;
            carry = t >> 32;
        }
        if carry != 0 {
            self.0.push(carry as u32);
        }
        let mut rem = 0u64;
        for limb in self.0.iter_mut().rev() {
            let t = (rem << 32) | u64::from(*limb);
            *limb = (t / u64::from(divisor)) as u32;
            rem = t % u64::from(divisor);
        }
        assert_eq!(rem, 0, "binomial update must divide exactly");
        while self.0.len() > 1 && self.0.last() == Some(&0) {
            self.0.pop();
        }
    }

    fn residue(&self, modulus: u32) -> u32 {
        self.0.iter().rev().fold(0u64, |rem, &limb| {
            ((rem << 32) | u64::from(limb)) % u64::from(modulus)
        }) as u32
    }
}

/// Computes h_n(c) mod n for each supplied integer translation.
/// The u16 input range confines this verifier to small moduli.
pub fn middle_coefficients(n: u16, shifts: &[i32]) -> Result<Vec<u16>, &'static str> {
    if n < 3 || n % 2 == 0 {
        return Err("the modulus must be odd and at least three");
    }
    if shifts.is_empty() {
        return Ok(Vec::new());
    }
    let modulus = u32::from(n);
    let k = modulus / 2;
    let first = k.div_ceil(2);
    // Expand (z³−z)^k = z^k (z²−1)^k at z=x+c. At i≥ceil(k/2)
    // the coefficient of c^(2i−k) is (−1)^(k−i) binom(k,i) binom(k+2i,2k).
    let mut left = Natural(vec![1]);
    for j in 1..=first {
        left.mul_div(k - j + 1, j);
    }
    let mut right = Natural(vec![if k % 2 == 0 { 1 } else { 2 * k + 1 }]);
    let mut coefficients = Vec::with_capacity((k - first + 1) as usize);
    for i in first..=k {
        let mut value = (left.residue(modulus) * right.residue(modulus)) % modulus;
        if (k - i) % 2 == 1 && value != 0 {
            value = modulus - value;
        }
        coefficients.push(value);
        if i < k {
            left.mul_div(k - i, i + 1);
            let top = k + 2 * i;
            right.mul_div(top + 1, top + 1 - 2 * k);
            right.mul_div(top + 2, top + 2 - 2 * k);
        }
    }
    Ok(shifts
        .iter()
        .map(|&shift| {
            let c = shift.rem_euclid(i32::from(n)) as u32;
            let c2 = c * c % modulus;
            let value = coefficients
                .iter()
                .rev()
                .fold(0, |acc, &coefficient| (acc * c2 + coefficient) % modulus);
            (if k % 2 == 0 {
                value
            } else {
                value * c % modulus
            }) as u16
        })
        .collect())
}

fn gcd(mut a: u16, mut b: u16) -> u16 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

/// Returns the proper gcd, if the middle coefficient exposes one.
pub fn split(n: u16, shift: i32) -> Result<Option<u16>, &'static str> {
    let h = middle_coefficients(n, &[shift])?[0];
    let d = gcd(n, h);
    Ok((1 < d && d < n).then_some(d))
}

#[cfg(test)]
mod tests {
    use super::*;

    // Independent oracle: multiply the cubic (m−1)/2 times, truncating above
    // degree m−1 after each multiplication. Only the small tests use this.
    fn direct(m: u16, shift: i32, modulus: u16) -> u16 {
        let modulus = i64::from(modulus);
        let c = i64::from(shift).rem_euclid(modulus);
        let cubic = [c * c * c - c, 3 * c * c - 1, 3 * c, 1].map(|a| a.rem_euclid(modulus));
        let mut poly = vec![0i64; usize::from(m)];
        poly[0] = 1;
        for power in 1..=usize::from(m / 2) {
            for i in (0..=(3 * power).min(poly.len() - 1)).rev() {
                poly[i] = (0..=3.min(i)).map(|j| cubic[j] * poly[i - j]).sum::<i64>() % modulus;
            }
        }
        poly[poly.len() - 1] as u16
    }

    #[test]
    fn direct_coefficient_at_small_odd_moduli() {
        assert!(middle_coefficients(1, &[1]).is_err());
        assert!(split(2, 1).is_err());
        assert!(middle_coefficients(3, &[]).unwrap().is_empty());
        let shifts = [-13, -1, 0, 1, 2, 3, i32::MIN];
        for n in (3..=189).step_by(2) {
            let actual = middle_coefficients(n, &shifts).unwrap();
            for (&c, h) in shifts.iter().zip(actual) {
                assert_eq!(h, direct(n, c, n), "n={n} c={c}");
            }
        }
    }

    #[test]
    fn gcd_examples_and_saturation() {
        assert_eq!(middle_coefficients(35, &[1]).unwrap(), [14]);
        assert_eq!(split(35, 1), Ok(Some(7)));
        assert_eq!(middle_coefficients(187, &[1, 2]).unwrap(), [0, 143]);
        assert_eq!(split(187, 1), Ok(None));
        assert_eq!(split(187, 2), Ok(Some(11)));
    }

    #[test]
    fn mixed_pairs_and_polynomial_bound() {
        let primes: Vec<u16> = (3u16..=97)
            .step_by(2)
            .filter(|&p| !(2..p).any(|d| p % d == 0))
            .collect();
        let mut pairs = 0;
        let mut shift_one_hits = 0;
        for &p in primes.iter().filter(|&&p| p % 4 == 3) {
            for &q in primes.iter().filter(|&&q| q % 4 == 1) {
                let n = p * q;
                let shifts: Vec<i32> = (0..q).map(i32::from).collect();
                let actual = middle_coefficients(n, &shifts).unwrap();
                let mut failures = 0;
                for (&c, &h) in shifts.iter().zip(&actual) {
                    let d = gcd(n, h);
                    assert!(d == p || d == n, "p={p} q={q} c={c}");
                    failures += u16::from(d == n);
                    if c < 4 {
                        let expected =
                            u32::from(direct(p, c, n)) * u32::from(direct(q, c, n)) % u32::from(n);
                        assert_eq!(u32::from(h), expected, "p={p} q={q} c={c}");
                    }
                }
                if p / 2 < q {
                    assert!(failures <= p / 2, "p={p} q={q} failures={failures}");
                }
                pairs += 1;
                shift_one_hits += usize::from(gcd(n, actual[1]) == p);
            }
        }
        assert_eq!((pairs, shift_one_hits), (143, 132));
    }
}
