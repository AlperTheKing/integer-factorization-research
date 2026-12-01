// Exact arithmetic is sized for odd products up to 40 bits.
pub const M: i64 = 315;
const STEP: i64 = M * M;
const BINS: usize = 16;

pub(super) fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

#[derive(Clone, Copy, Default)]
pub(super) struct Coeff {
    pub(super) a: i64,
    pub(super) c: i64,
}

pub(super) fn midpoint_width(a: i64, c: i64, low: f64, high: f64) -> f64 {
    let f = |u: f64| a as f64 * u + c as f64 / u;
    let lhs = f(low);
    let rhs = f(high);
    let t = (c as f64 / a as f64).sqrt();
    let min = if t > low && t < high {
        f(t)
    } else {
        lhs.min(rhs)
    };
    lhs.max(rhs) - min
}

struct Residue {
    j: i64,
    inverse: i64,
}
pub struct Tables {
    units: Vec<Residue>,
    inv_mod_m: [i64; M as usize],
    choices: Vec<Coeff>,
    linear: Vec<u64>,
    two_adic: Vec<u64>,
}

impl Tables {
    pub fn new() -> Self {
        let mut units = Vec::new();
        let mut inv_mod_m = [0; M as usize];
        for j in 1..M {
            if gcd(j as u64, M as u64) != 1 {
                continue;
            }
            let inv = (1..M).find(|v| v * j % M == 1).unwrap();
            let inverse = (inv * (2 - inv * j)).rem_euclid(STEP);
            inv_mod_m[j as usize] = inv;
            units.push(Residue { j, inverse });
        }
        let mut choices = vec![Coeff::default(); 2 * BINS * M as usize];
        for whole in 0..2 {
            for bin in 0..BINS {
                let alpha = 0.5 + (bin as f64 + 0.5) / (2 * BINS) as f64;
                let low = alpha.sqrt();
                let high = if whole == 0 { 1.0 } else { 1. / low };
                for slope in &units {
                    let mut best = (f64::INFINITY, i64::MAX, i64::MAX);
                    let slot = (whole * BINS + bin) * M as usize + slope.j as usize;
                    for a in 1..M {
                        let pos = a * slope.j % M;
                        for c in [pos, pos - M] {
                            let key = (midpoint_width(a, c, low, high), a.max(c.abs()), a);
                            if key < best {
                                best = key;
                                choices[slot] = Coeff { a, c };
                            }
                        }
                    }
                }
            }
        }
        // Linear sequence of discriminants in F_M, stored in 64-position chunks.
        let mut sq = [false; M as usize];
        for z in 0..M {
            sq[(z * z % M) as usize] = true;
        }
        let mut linear = vec![0; (M * M) as usize];
        for stride in 0..M {
            for start in 0..M {
                let mut mask = 0u64;
                let mut pos = start;
                for bit in 0..64 {
                    if sq[pos as usize] {
                        mask |= 1u64 << bit;
                    }
                    pos += stride;
                    if pos >= M {
                        pos -= M;
                    }
                }
                linear[(stride * M + start) as usize] = mask;
            }
        }
        let mut sq64 = [false; 64];
        for z in 0..64 {
            sq64[z * z % 64] = true;
        }
        let mut two_adic = vec![0; 64 * 64];
        for constant in 0..64i64 {
            for start in 0..64i64 {
                let mut mask = 0;
                for bit in 0..64 {
                    let s = start + bit * STEP;
                    if sq64[((s * s - constant) & 63) as usize] {
                        mask |= 1u64 << bit;
                    }
                }
                two_adic[(constant * 64 + start) as usize] = mask;
            }
        }
        Self {
            units,
            inv_mod_m,
            choices,
            linear,
            two_adic,
        }
    }

    pub fn bytes(&self) -> usize {
        self.units.capacity() * std::mem::size_of::<Residue>()
            + self.choices.capacity() * std::mem::size_of::<Coeff>()
            + (self.linear.capacity() + self.two_adic.capacity()) * 8
            + std::mem::size_of::<Self>()
    }

    pub fn solve(&self, n: u64, paired: bool, filtered: bool) -> (Option<u64>, Stats) {
        let width = n.ilog2() + 1;
        let mut stats = Stats::default();
        assert!(width <= 40 && width % 2 == 0);
        let g = gcd(n, M as u64);
        if g > 1 {
            return ((g < n).then_some(g), stats);
        }
        let bin = ((n >> (width - 5)) & 15) as usize;
        let upper = (1i64 << (width / 2)) - 1;
        let smaller = n.isqrt() as i64;
        let n = n as i64;
        let lower = (n + upper - 1) / upper;
        let inverse = self.inv_mod_m[(n % M) as usize];
        for &Residue { j, inverse: ji } in &self.units {
            let dual = n % M * (ji % M) % M;
            if paired && dual < j {
                continue;
            }
            let whole = paired && dual != j;
            let slope = j * j * inverse % M;
            let co = self.choices[(whole as usize * BINS + bin) * M as usize + slope as usize];
            let high = if whole { upper } else { smaller };
            let (lo, hi) = bounds(n, co, lower, high);
            let initial = (co.a * j + co.c * ((n % STEP) * ji % STEP)).rem_euclid(STEP);
            let first = lo + (initial - lo).rem_euclid(STEP);
            stats.classes += 1;
            if first > hi {
                continue;
            }
            let span = (hi - first) / STEP + 1;
            if let Some(d) = self.progression(n, co, first, span, filtered, &mut stats) {
                return (Some(d), stats);
            }
        }
        (None, stats)
    }

    fn progression(
        &self,
        n: i64,
        co: Coeff,
        first: i64,
        span: i64,
        filtered: bool,
        stats: &mut Stats,
    ) -> Option<u64> {
        let constant = 4 * co.a * co.c * n;
        let d0 = (first * first - constant) / STEP;
        debug_assert_eq!((first * first - constant) % STEP, 0);
        let stride = (2 * first).rem_euclid(M);
        let mask2 = self.two_adic[(((constant & 63) * 64) + (first & 63)) as usize];
        let mut start = 0i64;
        while start < span {
            let count = (span - start).min(64);
            let valid = u64::MAX >> (64 - count);
            let mut mask = if filtered {
                let index = (d0.rem_euclid(M) + stride * (start % M)) % M;
                valid & mask2 & self.linear[(stride * M + index) as usize]
            } else {
                valid
            };
            while mask != 0 {
                let offset = i64::from(mask.trailing_zeros());
                let t = start + offset;
                let s = first + t * STEP;
                let d = d0 + t * (2 * first + t * STEP);
                debug_assert!(d >= 0);
                let y = (d as f64).sqrt() as i64;
                stats.squares += 1;
                if y * y == d {
                    for val in [s - M * y, s + M * y, co.a, co.c] {
                        let g = gcd(val.unsigned_abs(), n as u64);
                        if g > 1 && g < n as u64 {
                            stats.candidates += (offset + 1) as usize;
                            return Some(g);
                        }
                    }
                }
                mask &= mask - 1;
            }
            stats.candidates += count as usize;
            start += count;
        }
        None
    }
}

pub(super) fn bounds(n: i64, co: Coeff, lo: i64, hi: i64) -> (i64, i64) {
    let Coeff { a, c } = co;
    let floors = |p: i64| a * p + (c * n).div_euclid(p);
    let ceils = |p: i64| a * p - (-c * n).div_euclid(p);
    let maximum = floors(lo).max(floors(hi));
    let minimum = if c > 0 && a * lo * lo <= c * n && c * n <= a * hi * hi {
        let target = (4 * a * c * n) as u64;
        let root = target.isqrt();
        (root + u64::from(root * root != target)) as i64
    } else {
        ceils(lo).min(ceils(hi))
    };
    (minimum, maximum)
}

#[derive(Default, Clone, Copy, PartialEq, Eq)]
pub struct Stats {
    pub classes: usize,
    pub candidates: usize,
    pub squares: usize,
}
