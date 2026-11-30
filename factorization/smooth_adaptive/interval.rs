//! Outward-rounded product bounds for recovering a proven exact quotient.
//! The caller records odd word factors whose product D divides its positive odd input X.
#[derive(Clone, Copy, Debug)]
pub struct Interval {
    lower: u64,
    upper: u64,
    shift: usize,
}

impl Interval {
    pub fn new() -> Self {
        Self {
            lower: 1,
            upper: 1,
            shift: 0,
        }
    }

    /// Multiply both endpoints by a known divisor factor and round outwards.
    pub fn push(&mut self, factor: u64) {
        if factor == 1 || self.lower == 0 {
            return;
        }
        if factor & 1 == 0 {
            self.lower = 0;
            return;
        }
        let high = u128::from(self.upper) * u128::from(factor);
        let low = u128::from(self.lower) * u128::from(factor);
        let discard = (128 - high.leading_zeros()).saturating_sub(63);
        self.lower = (low >> discard) as u64;
        self.upper = (((high - 1) >> discard) + 1) as u64;
        match self.shift.checked_add(discard as usize) {
            Some(total) => self.shift = total,
            None => self.lower = 0,
        }
    }

    /// Recover X/D when its high quotient word is unique throughout the interval.
    /// The little-endian limbs represent X and low_q must equal X/D modulo 2^64.
    pub fn recover(&self, limbs: &[u64], low_q: u64) -> Option<u128> {
        if self.lower == 0 || low_q & 1 == 0 || limbs.first()? & 1 == 0 {
            return None;
        }
        let shift = self.shift.checked_add(64)?;
        let z = shifted_word_pair(limbs, shift)?;
        if z < u128::from(self.lower) {
            return Some(u128::from(low_q));
        }
        // At D's upper endpoint the high quotient word is smallest.
        let high_word = z / u128::from(self.upper);
        if high_word > u128::from(u64::MAX) || z >= (high_word + 1) * u128::from(self.lower) {
            return None;
        }
        Some((high_word << 64) | u128::from(low_q))
    }
}

fn shifted_word_pair(limbs: &[u64], shift: usize) -> Option<u128> {
    let start = shift / 64;
    let offset = shift % 64;
    let tail = limbs.get(start..).unwrap_or(&[]);
    let word = |i| u128::from(*tail.get(i).unwrap_or(&0));
    if tail.get(3..).unwrap_or(&[]).iter().any(|&x| x != 0) || word(2) >> offset != 0 {
        return None;
    }
    let mut result = (word(0) | (word(1) << 64)) >> offset;
    if offset != 0 {
        result |= word(2) << (128 - offset);
    }
    Some(result)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn mul_word(x: &mut Vec<u64>, p: u64) {
        let mut carry = 0u128;
        for limb in x.iter_mut() {
            let v = u128::from(*limb) * u128::from(p) + carry;
            *limb = v as u64;
            carry = v >> 64;
        }
        if carry != 0 {
            x.push(carry as u64);
        }
    }

    #[test]
    fn multiply_and_recover_across_limb_boundaries() {
        // X is constructed using independent schoolbook arithmetic, without the enclosure.
        let qs = [
            1,
            3,
            (1u128 << 63) + 7,
            (1u128 << 64) + 1234567,
            (1u128 << 87) + 5138901,
            (1u128 << 102) + 593549341,
            (1u128 << 120) + 186521337,
            u128::MAX,
        ];
        let factors = [3u64, 5, 997, 997u64.pow(6), u64::MAX - 2, 37];
        let mut certified_wide = 0usize;
        for q in qs {
            let mut x = vec![q as u64, (q >> 64) as u64];
            let mut bounds = Interval::new();
            assert_eq!(bounds.recover(&x, q as u64), Some(q));
            for f in factors.into_iter().cycle().take(156) {
                mul_word(&mut x, f);
                bounds.push(f);
                if let Some(actual) = bounds.recover(&x, q as u64) {
                    assert_eq!(actual, q);
                    certified_wide += usize::from(q > u128::from(u64::MAX));
                }
                if q <= u128::from(u64::MAX) / 2 {
                    assert_eq!(bounds.recover(&x, q as u64), Some(q));
                }
            }
        }
        assert!(certified_wide > 128);
    }

    #[test]
    fn high_word_ambiguity_and_range() {
        let b = Interval {
            lower: 15,
            upper: 17,
            shift: 0,
        };
        // For X between 15B and 17B either zero or one high word is possible.
        assert_eq!(b.recover(&[3, 16], 3), None);
        let b = Interval::new();
        assert_eq!(b.recover(&[1, 0, 1], 1), None);
        assert_eq!(b.recover(&[1, 0, 0, 1], 1), None);
        assert_eq!(b.recover(&[1, 0, 0, 0], 1), Some(1));
        assert_eq!(b.recover(&[4], 1), None);
        assert_eq!(b.recover(&[1], 0), None);
    }
}
