//! Single-threaded Montgomery-curve ECM for odd moduli below 2^104.
//! All arithmetic uses safe Rust integer operations.

const B1_64: [u64; 3] = [0x35c8_f173_6f93_d040, 0x03d1_f2c0, 0];
const B1_128: [u64; 3] = [
    0xc4d6_1d61_478b_2780,
    0xfc5a_7c5f_a4ff_1061,
    0x008b_6b72_b1e9_0d10,
];
const BABIES: [usize; 4] = [1, 7, 11, 13];
const FIRST_GIANT: usize = 2;
const LAST_GIANT: usize = 51;
const POINT_COUNT: usize = BABIES.len() + LAST_GIANT - FIRST_GIANT + 1;

pub(crate) struct Ring {
    n: u128,
    lo: u64,
    hi: u64,
    neg_inverse: u64,
    one: u128,
    r2: u128,
}

impl Ring {
    pub(crate) fn new(n: u128) -> Option<Self> {
        if n < 3 || n >= 1u128 << 104 || n & 1 == 0 {
            return None;
        }
        let lo = n as u64;
        let mut inv = 1u64;
        for _ in 0..6 {
            inv = inv.wrapping_mul(2u64.wrapping_sub(lo.wrapping_mul(inv)));
        }
        let one = (u128::MAX % n + 1) % n;
        let mut r = Self {
            n,
            lo,
            hi: (n >> 64) as u64,
            neg_inverse: inv.wrapping_neg(),
            one,
            r2: one,
        };
        // 16 in Montgomery form, squared five times, represents 2^128.
        for _ in 0..4 {
            r.r2 = r.add(r.r2, r.r2);
        }
        for _ in 0..5 {
            r.r2 = r.mul(r.r2, r.r2);
        }
        Some(r)
    }

    #[inline(always)]
    pub(crate) fn add(&self, a: u128, b: u128) -> u128 {
        let s = a + b;
        if s >= self.n { s - self.n } else { s }
    }

    #[inline(always)]
    fn sub(&self, a: u128, b: u128) -> u128 {
        if a >= b { a - b } else { self.n - (b - a) }
    }

    #[inline(always)]
    fn round(&self, t: u128, limb: u64, b0: u64, b1: u64) -> u128 {
        // (t + limb*b + m*n)/2^64; choose m to cancel the low limb.
        // b1 and the top modulus limb have at most 40 bits, so the sum fits.
        let low = (limb as u128) * (b0 as u128) + (t as u64 as u128);
        let m = (low as u64).wrapping_mul(self.neg_inverse);
        let cancel = (m as u128) * (self.lo as u128) + (low as u64 as u128);
        (low >> 64)
            + (cancel >> 64)
            + (t >> 64)
            + (limb as u128) * (b1 as u128)
            + (m as u128) * (self.hi as u128)
    }

    #[inline(always)]
    pub(crate) fn mul(&self, a: u128, b: u128) -> u128 {
        let (b0, b1) = (b as u64, (b >> 64) as u64);
        let t = self.round(0, a as u64, b0, b1);
        let t = self.round(t, (a >> 64) as u64, b0, b1);
        if t >= self.n { t - self.n } else { t }
    }

    pub(crate) fn signed(&self, a: i128) -> u128 {
        let mag = a.unsigned_abs() % self.n;
        let e = self.mul(mag, self.r2);
        if a < 0 { self.sub(0, e) } else { e }
    }

    #[inline(always)]
    fn quarter(&self, e: u128) -> u128 {
        // Every odd n is its own inverse modulo four.
        let corr = (e as u64).wrapping_mul(self.lo).wrapping_neg() & 3;
        (e + (corr as u128) * self.n) >> 2
    }
}

pub(crate) fn gcd(mut a: u128, mut b: u128) -> u128 {
    if a == 0 {
        return b;
    }
    if b == 0 {
        return a;
    }
    let zeros = a.trailing_zeros().min(b.trailing_zeros());
    a >>= a.trailing_zeros();
    loop {
        b >>= b.trailing_zeros();
        if a > b {
            std::mem::swap(&mut a, &mut b);
        }
        b -= a;
        if b == 0 {
            return a << zeros;
        }
    }
}

fn inverse(value: u128, n: u128) -> Option<u128> {
    // n < 2^104; the Euclidean remainders and coefficients fit signed i128.
    let (mut old, mut new) = (n as i128, value as i128);
    let (mut a, mut b) = (0i128, 1i128);
    while new != 0 {
        let q = old / new;
        (old, new) = (new, old - q * new);
        (a, b) = (b, a - q * b);
    }
    (old == 1).then(|| a.rem_euclid(n as i128) as u128)
}

#[derive(Clone, Copy, Default)]
struct Point {
    x: u128,
    z: u128,
}

#[derive(Clone, Copy)]
enum Coefficient {
    Five,
    Nine,
    Other(u128),
}

impl Coefficient {
    #[inline(always)]
    fn apply(self, r: &Ring, e: u128) -> u128 {
        match self {
            Self::Five => r.sub(r.add(e, e), r.quarter(e)),
            Self::Nine => r.sub(r.add(r.add(e, e), e), r.quarter(e)),
            Self::Other(coeff) => r.mul(coeff, e),
        }
    }
}

#[inline(always)]
fn twice(r: &Ring, p: Point, a24: Coefficient) -> Point {
    let sum = r.add(p.x, p.z);
    let diff = r.sub(p.x, p.z);
    let aa = r.mul(sum, sum);
    let bb = r.mul(diff, diff);
    let e = r.sub(aa, bb);
    Point {
        x: r.mul(aa, bb),
        z: r.mul(e, r.add(bb, a24.apply(r, e))),
    }
}

#[inline(always)]
fn differential(r: &Ring, p: Point, q: Point, delta: Point, affine: bool) -> Point {
    let da = r.mul(r.sub(q.x, q.z), r.add(p.x, p.z));
    let cb = r.mul(r.add(q.x, q.z), r.sub(p.x, p.z));
    let sum = r.add(da, cb);
    let diff = r.sub(da, cb);
    let x = r.mul(sum, sum);
    Point {
        x: if affine { x } else { r.mul(delta.z, x) },
        z: r.mul(delta.x, r.mul(diff, diff)),
    }
}

fn ladder(r: &Ring, p: Point, words: &[u64], bits: usize, a24: Coefficient, affine: bool) -> Point {
    if bits == 1 {
        return p;
    }
    let (mut low, mut high) = (p, twice(r, p, a24));
    for i in (0..bits - 1).rev() {
        let odd = differential(r, low, high, p, affine);
        if words[i / 64] & (1u64 << (i % 64)) != 0 {
            low = odd;
            high = twice(r, high, a24);
        } else {
            high = odd;
            low = twice(r, low, a24);
        }
    }
    low
}

fn small_ladder(r: &Ring, p: Point, k: usize, a24: Coefficient) -> Point {
    ladder(
        r,
        p,
        &[k as u64],
        (usize::BITS - k.leading_zeros()) as usize,
        a24,
        false,
    )
}

fn point_factor(r: &Ring, p: Point) -> Option<u128> {
    if gcd(r.mul(p.x, p.z), r.n) == 1 {
        return None;
    }
    [p.z, p.x]
        .into_iter()
        .map(|v| gcd(r.n, v))
        .find(|&d| d > 1 && d < r.n)
}

fn stage_two(r: &Ring, q: Point, a24: Coefficient) -> Option<u128> {
    let stride = small_ladder(r, q, 30, a24);
    if let Some(d) = point_factor(r, stride) {
        return Some(d);
    }
    let mut table = [Point::default(); POINT_COUNT];
    let mut giants = [Point::default(); LAST_GIANT + 1];
    for (point, &j) in table.iter_mut().zip(&BABIES) {
        *point = small_ladder(r, q, j, a24);
    }
    giants[1] = stride;
    for i in FIRST_GIANT..=LAST_GIANT {
        let g = if stride.x == 0 || stride.z == 0 {
            small_ladder(r, q, 30 * i, a24)
        } else if i % 2 == 1 {
            differential(r, giants[i / 2], giants[i / 2 + 1], stride, false)
        } else {
            twice(r, giants[i / 2], a24)
        };
        giants[i] = g;
        table[BABIES.len() + i - FIRST_GIANT] = g;
    }
    // One inversion normalizes all finite points. Any nonunit can yield a split.
    let mut xs = [0u128; POINT_COUNT];
    let mut prefix = [0u128; POINT_COUNT];
    let mut product = r.one;
    for (i, p) in table.iter().enumerate() {
        prefix[i] = product;
        if p.z != 0 {
            product = r.mul(product, p.z);
        } else {
            let d = gcd(r.n, p.x);
            if d > 1 && d < r.n {
                return Some(d);
            }
        }
    }
    let d = gcd(r.n, product);
    if d != 1 {
        if d < r.n {
            return Some(d);
        }
        return table
            .iter()
            .map(|p| gcd(p.z, r.n))
            .find(|&f| f > 1 && f < r.n);
    }
    let mut inv = r.mul(inverse(r.mul(product, 1), r.n)?, r.r2);
    for (i, p) in table.iter().enumerate().rev() {
        if p.z != 0 {
            xs[i] = r.mul(p.x, r.mul(inv, prefix[i]));
            inv = r.mul(inv, p.z);
        }
    }
    for start in (BABIES.len()..POINT_COUNT).step_by(8) {
        let end = (start + 8).min(POINT_COUNT);
        let mut product = r.one;
        for i in start..end {
            if table[i].z == 0 {
                continue;
            }
            for j in 0..BABIES.len() {
                if table[j].z != 0 {
                    product = r.mul(product, r.sub(xs[i], xs[j]));
                }
            }
        }
        let g = gcd(r.n, product);
        if g == 1 {
            continue;
        }
        if g < r.n {
            return Some(g);
        }
        for i in start..end {
            if table[i].z == 0 {
                continue;
            }
            for j in 0..BABIES.len() {
                if table[j].z != 0 {
                    let d = gcd(r.n, r.sub(xs[i], xs[j]));
                    if d > 1 && d < r.n {
                        return Some(d);
                    }
                }
            }
        }
    }
    None
}

fn stages(r: &Ring, p: Point, a24: Coefficient, words: &[u64], bits: usize) -> Option<u128> {
    let q = ladder(r, p, words, bits, a24, p.z == r.one);
    if let Some(d) = point_factor(r, q) {
        return Some(d);
    }
    if q.x == 0 || q.z == 0 {
        return None;
    }
    stage_two(r, q, a24)
}

fn exponent(bound: u32) -> Option<(&'static [u64], usize)> {
    match bound {
        64 => Some((&B1_64, 90)),
        128 => Some((&B1_128, 184)),
        _ => None,
    }
}

fn start(r: &Ring, a: i64, num: i64, den: i64, words: &[u64], bits: usize) -> Option<u128> {
    if den == 0 {
        return None;
    }
    let p = Point {
        x: r.signed(num.into()),
        z: r.signed(den.into()),
    };
    let curve = r.signed(a.into());
    let xz = r.mul(p.x, p.z);
    let form = r.add(r.add(r.mul(p.x, p.x), r.mul(curve, xz)), r.mul(p.z, p.z));
    // A valid input and curve have a nonsingular discriminant, a unit
    // denominator and a nonzero character a*d*(a^2+A*a*d+d^2) at each prime.
    for value in [
        r.signed(a as i128 - 2),
        r.signed(a as i128 + 2),
        p.z,
        r.mul(xz, form),
    ] {
        let d = gcd(value, r.n);
        if d > 1 {
            return (d < r.n).then_some(d);
        }
    }
    let a24 = match a {
        5 => Coefficient::Five,
        9 => Coefficient::Nine,
        _ => Coefficient::Other(r.quarter(r.add(curve, r.add(r.one, r.one)))),
    };
    stages(r, p, a24, words, bits)
}

fn suyama(r: &Ring, words: &[u64], bits: usize) -> Option<u128> {
    // Sigma=11 gives x=24389/1331 and (A+2)/4=-35721/268279.
    for k in [
        268279u128,
        142884,
        1216000,
        1331,
        12545272353600,
        2357947691,
    ] {
        let d = gcd(k, r.n);
        if d > 1 {
            return (d < r.n).then_some(d);
        }
    }
    let inv = r.mul(inverse(268279 % r.n, r.n)?, r.r2);
    let coeff = Coefficient::Other(r.mul(r.signed(-35721), inv));
    stages(
        r,
        Point {
            x: r.signed(24389),
            z: r.signed(1331),
        },
        coeff,
        words,
        bits,
    )
}

/// Try one rational starting point on the curve with Montgomery coefficient A.
/// Unsupported bounds, invalid inputs, and a completed attempt with no split return None.
pub fn attempt_start(n: u128, a: i64, x_num: i64, x_den: i64, bound: u32) -> Option<u128> {
    let (words, bits) = exponent(bound)?;
    let r = Ring::new(n)?;
    start(&r, a, x_num, x_den, words, bits).filter(|&d| d > 1 && d < n && n % d == 0)
}

/// Try A=5,x=2 (`base`), then its residue-selected companion (`residue`),
/// or the single prescribed Suyama sigma=11 curve (`suyama11`).
pub fn attempt(n: u128, policy: &str, bound: u32) -> Option<u128> {
    let (words, bits) = exponent(bound)?;
    let r = Ring::new(n)?;
    let d = match policy {
        "base" => start(&r, 5, 2, 1, words, bits),
        "residue" => start(&r, 5, 2, 1, words, bits).or_else(|| {
            let (num, den) = if n % 4 == 1 && n % 8 == 5 {
                (-3, 1)
            } else if n % 4 == 1 && matches!(n % 12, 5 | 7) {
                (-2, 1)
            } else {
                (-24, 5)
            };
            start(&r, 5, num, den, words, bits)
        }),
        "suyama11" => suyama(&r, words, bits),
        _ => None,
    };
    d.filter(|&f| f > 1 && f < n && n % f == 0)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashMap;
    use std::path::PathBuf;

    fn ordinary_product(mut a: u128, mut b: u128, n: u128) -> u128 {
        let mut t = 0;
        while b > 0 {
            if b & 1 == 1 {
                t = (t + a) % n;
            }
            a = (a + a) % n;
            b >>= 1;
        }
        t
    }

    #[test]
    fn two_limb_reduction_agrees_with_add_and_double() {
        let mut state = 0x243f6a8885a308d3u64;
        let mut next = || {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            state
        };
        let special = [
            3,
            17,
            (1u128 << 63) - 1,
            (1u128 << 64) + 1,
            (1u128 << 72) - 1,
            (1u128 << 104) - 1,
        ];
        for index in 0..2048 {
            let rnd = ((next() as u128) << 64) | next() as u128;
            let n = if index < special.len() {
                special[index]
            } else {
                (rnd % ((1u128 << 104) - 3)) | 3
            };
            let r = Ring::new(n).unwrap();
            let a = ((next() as u128) << 64 | next() as u128) % n;
            let b = if index % 4 == 0 {
                n - 1
            } else {
                ((next() as u128) << 64 | next() as u128) % n
            };
            let ea = r.signed(a as i128);
            let eb = r.signed(b as i128);
            assert_eq!(r.mul(ea, 1), a);
            assert_eq!(r.mul(eb, 1), b);
            assert_eq!(r.mul(r.mul(ea, eb), 1), ordinary_product(a, b, n));
            assert_eq!(r.mul(r.add(ea, eb), 1), (a + b) % n);
            assert_eq!(r.mul(r.quarter(ea), 1) * 4 % n, a);
        }
    }

    #[test]
    fn saturated_blocks_and_global_infinity() {
        // Same local order 14 at 59 and 67: every collision has gcd n.
        let r = Ring::new(59 * 67).unwrap();
        assert_eq!(
            stages(
                &r,
                Point {
                    x: r.signed(2),
                    z: r.one
                },
                Coefficient::Five,
                &[6],
                3
            ),
            None
        );
        // Orders 16,28: combined Z product saturates; its individual Zs yield 13.
        let r = Ring::new(13 * 23).unwrap();
        assert_eq!(
            stages(
                &r,
                Point {
                    x: r.signed(2),
                    z: r.one
                },
                Coefficient::Five,
                &[1],
                1
            ),
            Some(13)
        );
        for n in [0, 1, 2, 4, 1u128 << 104] {
            assert_eq!(attempt(n, "residue", 128), None);
        }
        assert_eq!(attempt_start(77, 5, 2, 0, 64), None);
        assert_eq!(attempt(77, "unknown", 128), None);
        assert_eq!(attempt(77, "base", 0), None);
    }

    #[test]
    fn known_stage_two_split() {
        let n = 0x24c689b98f9008aa78ad6d;
        assert_eq!(attempt(n, "base", 128), None);
        assert_eq!(attempt(n, "residue", 128), Some(6_181_921_368_631));
        assert_eq!(attempt_start(n, 5, 4, 1, 128), Some(6_181_921_368_631));
        assert_eq!(attempt_start(n, 5, -3, 1, 128), Some(6_181_921_368_631));
    }

    #[test]
    fn suyama_produces_a_proper_divisor_on_synthetic_inputs() {
        let primes = [
            101u128, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151, 157, 163,
        ];
        let q = 1_000_003u128;
        let mut count = 0;
        for p in primes {
            let n = p * q;
            for bound in [64, 128] {
                if let Some(d) = attempt(n, "suyama11", bound) {
                    assert!(d == p || d == q);
                    // These primes are coprime to every Suyama setup constant.
                    assert!(
                        [268279, 142884, 1216000, 1331, 12545272353600, 2357947691]
                            .iter()
                            .all(|&k| gcd(n, k) == 1)
                    );
                    count += 1;
                }
            }
        }
        assert!(count > 0);
    }

    fn hex(s: &str) -> u128 {
        u128::from_str_radix(s, 16).unwrap()
    }

    fn same_projective(r: &Ring, actual: Point, expected: (u128, u128), primes: [u128; 2]) {
        let (x, z) = (r.mul(actual.x, 1), r.mul(actual.z, 1));
        for p in primes {
            assert!(x % p != 0 || z % p != 0);
            assert!(expected.0 % p != 0 || expected.1 % p != 0);
            assert_eq!(
                (x % p) * (expected.1 % p) % p,
                (z % p) * (expected.0 % p) % p
            );
        }
    }

    #[test]
    #[ignore = "set RUST104_ECM_FIXTURES to the published twist104 directory"]
    fn public_curve_ledgers() {
        let directory = PathBuf::from(std::env::var_os("RUST104_ECM_FIXTURES").unwrap());
        let mut records = 0;
        let mut hits = 0;
        let mut outcomes = HashMap::new();
        for filename in [
            "service_diagnostic_points.tsv",
            "service_points.tsv",
            "service_suyama_points.tsv",
        ] {
            let text = std::fs::read_to_string(directory.join(filename)).unwrap();
            for line in text.lines().skip(1) {
                let f: Vec<_> = line.split('\t').collect();
                let n = hex(f[2]);
                let (a, num, den, bound) = (
                    f[5].parse::<i64>().unwrap(),
                    f[6].parse::<i64>().unwrap(),
                    f[7].parse::<i64>().unwrap(),
                    f[8].parse::<u32>().unwrap(),
                );
                let expected = hex(f[9]);
                let r = Ring::new(n).unwrap();
                let coeff = match a {
                    5 => Coefficient::Five,
                    9 => Coefficient::Nine,
                    11 => Coefficient::Other(r.mul(
                        r.signed(-35721),
                        r.signed(inverse(268279 % n, n).unwrap() as i128),
                    )),
                    _ => panic!("unsupported published test coefficient"),
                };
                let actual = if a == 11 {
                    attempt(n, "suyama11", bound)
                } else {
                    attempt_start(n, a, num, den, bound)
                };
                assert_eq!(
                    actual,
                    if expected == 0 { None } else { Some(expected) },
                    "{line}"
                );
                let (words, bits) = exponent(bound).unwrap();
                let primes = [hex(f[3]), hex(f[4])];
                if f[11] == "1" {
                    let q = ladder(
                        &r,
                        Point {
                            x: r.signed(num.into()),
                            z: r.signed(den.into()),
                        },
                        words,
                        bits,
                        coeff,
                        den == 1,
                    );
                    same_projective(&r, q, (hex(f[12]), hex(f[13])), primes);
                    if f[14] == "1" {
                        same_projective(
                            &r,
                            small_ladder(&r, q, 30, coeff),
                            (hex(f[15]), hex(f[16])),
                            primes,
                        );
                    }
                }
                outcomes.insert((n, bound, a, num, den), actual);
                records += 1;
                hits += usize::from(expected != 0);
            }
        }
        let mut policies = 0;
        for (&(n, bound, a, num, den), &base) in &outcomes {
            if (a, num, den) != (5, 2, 1) {
                continue;
            }
            // Evaluate the character classes independently of the runtime residue branch.
            let (rx, rd) = match n % 24 {
                5 | 13 => (-3, 1),
                17 => (-2, 1),
                _ => (-24, 5),
            };
            assert_eq!(attempt(n, "base", bound), base);
            assert_eq!(
                attempt(n, "residue", bound),
                base.or(outcomes[&(n, bound, 5, rx, rd)])
            );
            policies += 2;
        }
        assert_eq!((records, hits, policies), (13_728, 9, 792));
        eprintln!("{records} public attempts, {hits} verified splits, {policies} policy checks");
    }
}
