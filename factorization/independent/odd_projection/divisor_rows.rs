//! Combine a monic sieve row x² − N and a multiplicative-order test on x/B,
//! for every divisor B of the row's 127-smooth part. Supports odd N < 2^104.
#[allow(dead_code)]
#[path = "../../rust104/src/curve.rs"]
mod curve;
use curve::{gcd, Ring};

const PRIMES: [u64; 31] = [
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97,
    101, 103, 107, 109, 113, 127,
];

#[derive(Default)]
struct Counts {
    rows: u64,
    divisors: u64,
    powers: u64,
    saturated: u64,
    peak_divisors: usize,
}

fn power(ring: &Ring, mut base: u128, mut e: u128) -> u128 {
    let mut value = ring.signed(1);
    while e > 0 {
        if e & 1 != 0 {
            value = ring.mul(value, base);
        }
        e >>= 1;
        if e != 0 {
            base = ring.mul(base, base);
        }
    }
    value
}

fn stage_one_exponent() -> u128 {
    (2..=64u128).fold(1, |m, k| m / gcd(m, k) * k)
}

struct Probe {
    n: u128,
    ring: Ring,
    exponent: u128,
    include_divisors: bool,
    prime_images: [Option<u128>; PRIMES.len()],
    images: Vec<u128>,
    counts: Counts,
}

impl Probe {
    fn new(n: u128, mode: u32) -> Self {
        let exponent = match mode {
            1 => 1, // Unpowered signed gcds on the same row divisors.
            2 | 3 => (n - 1) >> (n - 1).trailing_zeros(),
            4 => stage_one_exponent(), // Smooth order control on identical bases.
            _ => panic!("unknown probe mode"),
        };
        Self {
            n,
            ring: Ring::new(n).expect("expected odd N in [3,2^104)"),
            exponent,
            include_divisors: mode != 2,
            prime_images: [None; PRIMES.len()],
            images: Vec::new(),
            counts: Counts::default(),
        }
    }

    fn image(&mut self, a: u128) -> u128 {
        let encoded = self.ring.signed(a as i128);
        if self.exponent == 1 {
            encoded
        } else {
            self.counts.powers += 1;
            power(&self.ring, encoded, self.exponent)
        }
    }

    fn divisor_images(&mut self, mut residual: u64) {
        self.images.clear();
        self.images.push(self.ring.signed(1));
        if !self.include_divisors {
            return;
        }
        for (i, p) in PRIMES.into_iter().enumerate() {
            if residual == 1 {
                break;
            }
            if residual % p != 0 {
                continue;
            }
            let base = match self.prime_images[i] {
                Some(base) => base,
                None => {
                    let base = self.image(p.into());
                    self.prime_images[i] = Some(base);
                    base
                }
            };
            let width = self.images.len();
            while residual % p == 0 {
                residual /= p;
                let start = self.images.len() - width;
                for j in start..start + width {
                    self.images.push(self.ring.mul(self.images[j], base));
                }
            }
        }
    }

    fn row(&mut self, x: u128) -> Option<u128> {
        let n = self.n;
        self.counts.rows += 1;
        let early = gcd(x, n);
        if early > 1 && early < n {
            return Some(early);
        }
        let residual = u64::try_from(x * x - n).expect("row residual must fit u64");
        assert!(residual > 0 && early == 1);
        self.divisor_images(residual);
        self.counts.peak_divisors = self.counts.peak_divisors.max(self.images.len());
        self.counts.divisors += self.images.len() as u64;
        let root = self.image(x);
        let squared = self.ring.mul(root, root);
        let mut product = self.ring.signed(1);
        for &image in &self.images {
            let difference = squared.abs_diff(self.ring.mul(image, image));
            product = self.ring.mul(product, difference);
        }
        let d = gcd(product, n);
        if d == 1 {
            return None;
        }
        if d < n {
            return Some(d);
        }
        self.counts.saturated += 1;
        for &image in &self.images {
            for diff in [root.abs_diff(image), self.ring.add(root, image)] {
                let d = gcd(diff, n);
                if d > 1 && d < n {
                    return Some(d);
                }
            }
        }
        None
    }
}

// ABI shared with solver.c. All five counters are for the speculative stage.
#[no_mangle]
pub unsafe extern "C" fn solver_split(hi: u64, lo: u64, mode: u32, stats: *mut u64) -> u64 {
    let n = (u128::from(hi) << 64) | u128::from(lo);
    let mut probe = Probe::new(n, mode);
    let start = n.isqrt() + 1;
    let factor = (start..start + 16).find_map(|x| probe.row(x));
    let c = &probe.counts;
    unsafe {
        std::slice::from_raw_parts_mut(stats, 5).copy_from_slice(&[
            c.rows,
            c.divisors,
            c.powers,
            c.saturated,
            c.peak_divisors as u64,
        ]);
    }
    factor.map_or(0, |d| d.min(n / d) as u64)
}

#[cfg(test)]
mod divisor_tests {
    use super::*;
    #[test]
    fn four_label_relation() {
        let mut probe = Probe::new(23_711, 3);
        let factor = probe.row(741).unwrap();
        assert!([131, 181].contains(&factor));
        assert_eq!(probe.counts.divisors, 8); // Includes 2, 5 and 107 but omits 491.
        assert_eq!(Probe::new(23_711, 2).row(741), None);
    }
    #[test]
    fn exact_divisors_retain_multiplicities() {
        let mut probe = Probe::new(23_711, 1);
        probe.divisor_images(2 * 2 * 3 * 3 * 3 * 137);
        let mut divisors: Vec<_> = probe.images.iter().map(|&x| probe.ring.mul(x, 1)).collect();
        divisors.sort_unstable();
        assert_eq!(divisors, [1, 2, 3, 4, 6, 9, 12, 18, 27, 36, 54, 108]);
    }
}
