use super::progression::{gcd, midpoint_width, Coeff, Stats};
const BINS: usize = 16;
const ODD: i64 = 315;

#[derive(Clone, Copy)]
struct Plan {
    a: i16,
    c: i16,
    aj: i32,
    ci: i32,
    fixed: bool,
}
#[derive(Clone, Copy)]
struct End {
    p: i64,
    quotient: i64,
    rem: i64,
    reciprocal: i64,
}
impl End {
    fn new(n: i64, p: i64) -> Self {
        Self {
            p,
            quotient: n / p,
            rem: n % p,
            reciprocal: (1i64 << 40) / p,
        }
    }
    fn eval(self, a: i64, c: i64) -> (i64, i64) {
        let z = c * self.rem;
        let mut q = (z * self.reciprocal) >> 40;
        let mut r = z - q * self.p;
        if r < 0 {
            q -= 1;
            r += self.p;
        } else if r >= self.p {
            q += 1;
            r -= self.p;
        }
        let floor = a * self.p + c * self.quotient + q;
        (floor, floor + i64::from(r != 0))
    }
}
fn inverse(a: i64, m: i64) -> i64 {
    let (mut x, mut y, mut u, mut v) = (a, m, 1, 0);
    while y != 0 {
        let q = x / y;
        (x, y) = (y, x - q * y);
        (u, v) = (v, u - q * v);
    }
    assert_eq!(x, 1);
    u.rem_euclid(m)
}
fn masks<const W: usize>(quadratic: i64) -> Vec<u64> {
    let mut sq = [false; W];
    for z in 0..W {
        sq[z * z % W] = true;
    }
    let mut rows = vec![0u64; W * W];
    for linear in 0..W {
        for start in 0..W {
            let mut mask = 0;
            let mut d = start;
            let mut diff = (linear + quadratic as usize) % W;
            let step = (2 * quadratic as usize) % W;
            for k in 0..64 {
                if sq[d] {
                    mask |= 1u64 << k;
                }
                d += diff;
                if d >= W {
                    d -= W;
                }
                diff += step;
                if diff >= W {
                    diff -= W;
                }
            }
            rows[linear * W + start] = mask;
        }
    }
    rows
}
pub struct Cached<const M: i64, const B: i64> {
    plans: Vec<Vec<Plan>>,
    odd: Vec<u64>,
    binary: Vec<u64>,
}
impl<const M: i64, const B: i64> Cached<M, B> {
    pub fn new() -> Self {
        assert!(M % ODD == 0 && (B == 1 || (B == 2 && M % 2 == 0)));
        let cm = B * M;
        let step = B * M * M;
        let residues: Vec<_> = (1..cm).filter(|r| gcd(*r as u64, cm as u64) == 1).collect();
        let mut coefficients = vec![Coeff::default(); 2 * BINS * cm as usize];
        for whole in 0..2 {
            for bin in 0..BINS {
                let low = (0.5 + (bin as f64 + 0.5) / (2 * BINS) as f64).sqrt();
                let high = if whole == 0 { 1.0 } else { 1. / low };
                for &slope in &residues {
                    let slot = (whole * BINS + bin) * cm as usize + slope as usize;
                    let mut best = (f64::INFINITY, i64::MAX, i64::MAX);
                    for a in 1..cm {
                        let pos = a * slope % cm;
                        for c in [pos, pos - cm] {
                            let key = (midpoint_width(a, c, low, high), a.max(c.abs()), a);
                            if key < best {
                                best = key;
                                coefficients[slot] = Coeff { a, c };
                            }
                        }
                    }
                }
            }
        }
        let units: Vec<_> = (1..M)
            .filter(|j| gcd(*j as u64, M as u64) == 1)
            .map(|j| (j, inverse(j, step)))
            .collect();
        let mut plans = vec![Vec::new(); cm as usize * BINS];
        for &n0 in &residues {
            let inv = inverse(n0, cm);
            for bin in 0..BINS {
                let row = &mut plans[n0 as usize * BINS + bin];
                for &(j, ji) in &units {
                    let dual = n0 * (ji % M) % M;
                    if dual < j {
                        continue;
                    }
                    let fixed = dual == j;
                    let slope = (j * (j + (B - 1) * M) % cm) * inv % cm;
                    let Coeff { a, c } = coefficients
                        [(usize::from(!fixed) * BINS + bin) * cm as usize + slope as usize];
                    row.push(Plan {
                        a: a as i16,
                        c: c as i16,
                        aj: (a * j) as i32,
                        ci: (c * ji).rem_euclid(step) as i32,
                        fixed,
                    });
                }
                row.shrink_to_fit();
            }
        }
        Self {
            plans,
            odd: masks::<315>(0),
            binary: masks::<64>((B * B * M * M) & 63),
        }
    }
    pub fn bytes(&self) -> usize {
        std::mem::size_of::<Self>()
            + self.plans.capacity() * std::mem::size_of::<Vec<Plan>>()
            + self
                .plans
                .iter()
                .map(|r| r.capacity() * std::mem::size_of::<Plan>())
                .sum::<usize>()
            + (self.odd.capacity() + self.binary.capacity()) * 8
    }
    pub fn solve(&self, n: u64, filter: bool) -> (Option<u64>, Stats) {
        let mut stats = Stats::default();
        let g = gcd(n, M as u64);
        if g > 1 {
            return ((g < n).then_some(g), stats);
        }
        let w = n.ilog2() + 1;
        let bin = ((n >> (w - 5)) & 15) as usize;
        let u = (1i64 << (w / 2)) - 1;
        let n = n as i64;
        let low = End::new(n, (n + u - 1) / u);
        let high = End::new(n, u);
        let middle = End::new(n, (n as u64).isqrt() as i64);
        let m2 = M * M;
        let step = B * m2;
        let nstep = n % step;
        for row in &self.plans[(n % (M * B)) as usize * BINS + bin] {
            let a = i64::from(row.a);
            let c = i64::from(row.c);
            let end = if row.fixed { middle } else { high };
            let (lf, lc) = low.eval(a, c);
            let (hf, hc) = end.eval(a, c);
            let hi = lf.max(hf);
            let cn = c * n;
            let lo = if c > 0 && a * low.p * low.p <= cn && cn <= a * end.p * end.p {
                let z = (4 * a * cn) as u64;
                let y = (z as f64).sqrt() as u64;
                (y + u64::from(y * y < z)) as i64
            } else {
                lc.min(hc)
            };
            let residue = (i64::from(row.aj) + i64::from(row.ci) * nstep) % step;
            let first = lo + (residue - lo).rem_euclid(step);
            stats.classes += 1;
            if first > hi {
                continue;
            }
            let span = (hi - first) / step + 1;
            let d0 = (first * first - 4 * a * cn) / m2;
            debug_assert_eq!((first * first - 4 * a * cn) % m2, 0);
            let linear = 2 * B * first;
            let stride = linear.rem_euclid(ODD);
            let mask2 = self.binary[(((linear & 63) * 64) + (d0 & 63)) as usize];
            let mut start = 0;
            while start < span {
                let count = (span - start).min(64);
                let valid = u64::MAX >> (64 - count);
                let mut mask = if filter {
                    let pos = (d0 % ODD + stride * (start % ODD)) % ODD;
                    valid & mask2 & self.odd[(stride * ODD + pos) as usize]
                } else {
                    valid
                };
                while mask != 0 {
                    let offset = i64::from(mask.trailing_zeros());
                    let t = start + offset;
                    let d = d0 + t * (linear + t * B * B * m2);
                    let z = (d as f64).sqrt() as i64;
                    stats.squares += 1;
                    if z * z == d {
                        let s = first + t * step;
                        for val in [s - M * z, s + M * z, a, c] {
                            let g = gcd(val.unsigned_abs(), n as u64);
                            if g > 1 && g < n as u64 {
                                stats.candidates += (offset + 1) as usize;
                                return (Some(g), stats);
                            }
                        }
                    }
                    mask &= mask - 1;
                }
                stats.candidates += count as usize;
                start += count;
            }
        }
        (None, stats)
    }
}
