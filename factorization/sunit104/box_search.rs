// Scalar linear-relation box for synthetic balanced products. The determinant bound
// makes removal of the large prime coordinates exact for every subset of rows.
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Wide {
    hi: u64,
    lo: u128,
}

impl Wide {
    fn at(n: u128, v: u32, d: i32) -> Self {
        let low_limb = (n as u64 as u128) * u128::from(v);
        let high_limb = (n >> 64) * u128::from(v) + (low_limb >> 64);
        let lo = (high_limb << 64) | u128::from(low_limb as u64);
        let hi = (high_limb >> 64) as u64;
        if d >= 0 {
            let (lo, carry) = lo.overflowing_add(d as u128);
            Self {
                hi: hi + u64::from(carry),
                lo,
            }
        } else {
            let (lo, borrow) = lo.overflowing_sub(u128::from(d.unsigned_abs()));
            Self {
                hi: hi
                    .checked_sub(u64::from(borrow))
                    .expect("nonpositive interval"),
                lo,
            }
        }
    }

    fn div_rem(self, prime: u32) -> (Self, u32) {
        let p = u128::from(prime);
        if self.hi == 0 {
            return (
                Self {
                    hi: 0,
                    lo: self.lo / p,
                },
                (self.lo % p) as u32,
            );
        }
        let upper = (u128::from(self.hi) << 64) | (self.lo >> 64);
        let lower = ((upper % p) << 64) | u128::from(self.lo as u64);
        let q_upper = upper / p;
        (
            Self {
                hi: (q_upper >> 64) as u64,
                lo: (q_upper << 64) | (lower / p),
            },
            (lower % p) as u32,
        )
    }

    fn exact_sqrt(self) -> Option<u128> {
        if self.hi == 0 {
            let r = self.lo.isqrt();
            return (r * r == self.lo).then_some(r);
        }
        // Base-four square root. The largest supported value has only 131 bits.
        let top = 127 + (64 - self.hi.leading_zeros());
        let (mut root, mut remainder) = (0u128, 0u128);
        for shift in (0..=(top / 2)).rev() {
            let bit = shift * 2;
            let pair = if bit >= 128 {
                u128::from((self.hi >> (bit - 128)) & 3)
            } else {
                (self.lo >> bit) & 3
            };
            remainder = remainder * 4 + pair;
            let trial = 4 * root + 1;
            root *= 2;
            if remainder >= trial {
                remainder -= trial;
                root += 1;
            }
        }
        (remainder == 0).then_some(root)
    }
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn add_mod(x: u128, y: u128, n: u128) -> u128 {
    if x >= n - y {
        x - (n - y)
    } else {
        x + y
    }
}

fn mul_mod(mut x: u128, mut y: u128, n: u128) -> u128 {
    if let Some(prod) = x.checked_mul(y) {
        return prod % n;
    }
    let mut value = 0;
    while y != 0 {
        if y & 1 != 0 {
            value = add_mod(value, x, n);
        }
        x = add_mod(x, x, n);
        y >>= 1;
    }
    value
}

pub struct BoxSpec {
    radius: i32,
    max_v: u32,
    primes: Vec<u32>,
    allowed: Vec<Vec<bool>>,
}

impl BoxSpec {
    pub fn new(max_v: u32, radius: i32) -> Self {
        assert!(max_v > 0 && max_v <= 4 && radius > 0 && radius <= 4096);
        let bound = 2 * max_v * radius as u32;
        let mut composite = vec![false; bound as usize + 1];
        let mut primes = Vec::new();
        for p in 2..=bound as usize {
            if composite[p] {
                continue;
            }
            primes.push(p as u32);
            for j in (p * p..=bound as usize).step_by(p) {
                composite[j] = true;
            }
        }
        let allowed = (1..=max_v)
            .map(|v| {
                (-radius..=radius)
                    .map(|d| d != 0 && gcd(u128::from(v), u128::from(d.unsigned_abs())) == 1)
                    .collect()
            })
            .collect();
        Self {
            radius,
            max_v,
            primes,
            allowed,
        }
    }
}

#[derive(Default, Debug)]
pub struct Stats {
    pub total: usize,
    pub eligible: usize,
    pub rank: usize,
    pub deps: usize,
    pub splitting_deps: usize,
    pub factor: Option<u128>,
}

#[derive(Clone)]
struct Row {
    // Signed u*d = sign * square^2 * product(labels); lhs square is d^2 mod N.
    // Label zero represents the sign and has no prime multiplier.
    labels: Vec<u32>,
    square: u128,
    other: u128,
}
impl Row {
    fn multiply(&mut self, other: &Row, n: u128) {
        self.square = mul_mod(self.square, other.square, n);
        self.other = mul_mod(self.other, other.other, n);
        let (mut i, mut j) = (0, 0);
        let mut merged = Vec::with_capacity(self.labels.len() + other.labels.len());
        while i < self.labels.len() && j < other.labels.len() {
            let a = self.labels[i];
            let b = other.labels[j];
            if a == b {
                if a != 0 {
                    self.square = mul_mod(self.square, u128::from(a) % n, n);
                }
                i += 1;
                j += 1;
            } else if a < b {
                merged.push(a);
                i += 1;
            } else {
                merged.push(b);
                j += 1;
            }
        }
        merged.extend_from_slice(&self.labels[i..]);
        merged.extend_from_slice(&other.labels[j..]);
        self.labels = merged;
    }
}

fn factor_row(n: u128, v: u32, d: i32, primes: &[u32], rough: Wide, rough_root: u128) -> Row {
    let mut val = Wide::at(n, v, d);
    let mut denom = d.unsigned_abs();
    let mut square = rough_root % n;
    let mut labels = Vec::new();
    if d < 0 {
        labels.push(0);
    }
    for &p in primes {
        if val == rough && denom == 1 {
            break;
        }
        let mut e = 0;
        if val != rough {
            loop {
                let (q, r) = val.div_rem(p);
                if r != 0 {
                    break;
                }
                val = q;
                e += 1;
            }
        }
        while denom % p == 0 {
            denom /= p;
            e += 1;
        }
        for _ in 0..e / 2 {
            square = mul_mod(square, u128::from(p) % n, n);
        }
        if e % 2 != 0 {
            labels.push(p);
        }
    }
    assert_eq!(val, rough);
    assert_eq!(denom, 1);
    Row {
        square,
        other: u128::from(d.unsigned_abs()) % n,
        labels,
    }
}

pub fn scan(n: u128, spec: &BoxSpec) -> Stats {
    assert!(n > spec.radius as u128);
    let mut stats = Stats::default();
    // The public benchmark has factors above the radius. Keep divisors found by
    // the unit check available on smaller controls, also when counting all rows.
    for &p in spec.primes.iter().take_while(|&&p| p <= spec.radius as u32) {
        if n % u128::from(p) == 0 {
            stats.factor = Some(u128::from(p));
            break;
        }
    }
    let mut pivots = BTreeMap::<u32, Row>::new();
    let radius = spec.radius;
    let residues: Vec<_> = spec
        .primes
        .iter()
        .map(|&p| (n % u128::from(p)) as u32)
        .collect();
    for v in 1..=spec.max_v {
        let allowed = &spec.allowed[v as usize - 1];
        let mut residuals: Vec<_> = (-radius..=radius).map(|d| Wide::at(n, v, d)).collect();
        for (&p, &r) in spec.primes.iter().zip(&residues) {
            let start = (radius.rem_euclid(p as i32) as u32 + p - (r * v) % p) % p;
            for k in (start as usize..residuals.len()).step_by(p as usize) {
                if !allowed[k] {
                    continue;
                }
                let value = &mut residuals[k];
                let (mut q, r) = value.div_rem(p);
                assert_eq!(r, 0);
                loop {
                    let (next, r) = q.div_rem(p);
                    if r != 0 {
                        break;
                    }
                    q = next;
                }
                *value = q;
            }
        }
        for (k, rough) in residuals.into_iter().enumerate() {
            if !allowed[k] {
                continue;
            }
            stats.total += 1;
            let Some(root) = rough.exact_sqrt() else {
                continue;
            };
            stats.eligible += 1;
            let d = k as i32 - radius;
            let mut row = factor_row(n, v, d, &spec.primes, rough, root);
            loop {
                let Some(&lead) = row.labels.last() else {
                    stats.deps += 1;
                    assert_eq!(
                        mul_mod(row.square, row.square, n),
                        mul_mod(row.other, row.other, n)
                    );
                    let g = gcd(row.square.abs_diff(row.other), n);
                    if g > 1 && g < n {
                        stats.splitting_deps += 1;
                        stats.factor.get_or_insert(g);
                    }
                    break;
                };
                if let Some(prev) = pivots.get(&lead) {
                    row.multiply(prev, n);
                } else {
                    pivots.insert(lead, row);
                    stats.rank += 1;
                    break;
                }
            }
        }
    }
    assert_eq!(stats.eligible, stats.deps + stats.rank);
    stats
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn wide_ops() {
        let n = u128::MAX;
        assert_eq!(Wide::at(n, 4, 4), Wide { hi: 4, lo: 0 });
        assert_eq!(Wide::at(n, 4, 4).exact_sqrt(), Some(1u128 << 65));
        assert_eq!(Wide::at(n, 4, 3).exact_sqrt(), None);
        assert_eq!(Wide::at(n, 4, 2).div_rem(2), (Wide { hi: 1, lo: n }, 0));
        let root = (1u128 << 64) + 511;
        let sq = Wide {
            hi: 1,
            lo: (1022u128 << 64) + 511 * 511,
        };
        assert_eq!(sq.exact_sqrt(), Some(root));
    }
    #[test]
    fn direct_dependency() {
        // v=1, d=1, N+1=65538^2; both prime factors exceed the entire offset range.
        let stats = scan(65537 * 65539, &BoxSpec::new(1, 4));
        assert!(stats.splitting_deps > 0);
        assert!(matches!(stats.factor, Some(65537) | Some(65539)));
    }
}
