//! Exact segmentation of a reciprocal-symmetric real factor interval.
#[path = "sieved.rs"]
mod sieved;
use super::{best, ceildiv, draw, gcd, inverse, Bound, Row, Z};
pub use sieved::{audit as audit_sieved, measure as measure_sieved};
use std::collections::BTreeSet;

const HALF: usize = 4;
const LAST: usize = 2 * HALF;
const POINTS: usize = LAST + 1;

struct End {
    x: Z,
    y: Z,
    upper: bool,
    central: bool,
}
impl End {
    fn make(n: Z, u: Z, t: usize) -> Self {
        let i = t.min(LAST - t) as Z;
        let x = (HALF as Z - i) * n + i * n.isqrt() * u;
        let y = HALF as Z * u;
        let g = gcd(x, y);
        Self {
            x: x / g,
            y: y / g,
            upper: t > HALF,
            central: t == HALF,
        }
    }
    fn value(&self, n: Z, a: Z, c: Z) -> Bound {
        if self.central {
            return Bound::radical(a + c, n);
        }
        let (a, c) = if self.upper { (c, a) } else { (a, c) };
        Bound::ratio(
            a * self.x * self.x + c * n * self.y * self.y,
            self.x * self.y,
        )
    }
    fn derivative(&self, n: Z, a: Z, c: Z) -> Z {
        if self.central {
            (a - c).signum()
        } else if self.upper {
            (a * n * self.y * self.y - c * self.x * self.x).signum()
        } else {
            (a * self.x * self.x - c * n * self.y * self.y).signum()
        }
    }
    fn cmp_factor(&self, n: Z, p: Z) -> Z {
        if self.central {
            (n - p * p).signum()
        } else if self.upper {
            (n * self.y - p * self.x).signum()
        } else {
            (self.x - p * self.y).signum()
        }
    }
}

type Cells = [[Z; POINTS]; POINTS];
struct Grid {
    lens: Cells,
    fixed: bool,
}
fn raw_rows(n: Z, u: Z, m: Z, j: Z, ninv: Z, mut visit: impl FnMut(Z, Z, Z, &Cells, &Cells)) {
    let ends: Vec<_> = (0..POINTS).map(|i| End::make(n, u, i)).collect();
    let sq = m * m;
    let jinv = inverse(j, sq);
    let slope = j * j * ninv % m;
    for a in 1..=m {
        let mut c = (a * slope).rem_euclid(m) - m;
        while c <= m {
            if c != 0 {
                let residue = (a * j + c * (n % sq) * jinv).rem_euclid(sq);
                let mut lows = [0; POINTS];
                let mut highs = [0; POINTS];
                let mut signs = [0; POINTS];
                for (i, end) in ends.iter().enumerate() {
                    let b = end.value(n, a, c);
                    lows[i] = ceildiv(b.ceil - residue, sq);
                    highs[i] = (b.floor - residue).div_euclid(sq);
                    signs[i] = end.derivative(n, a, c);
                }
                let critical = if c > 0 {
                    ceildiv(Bound::radical(2, a * c * n).ceil - residue, sq)
                } else {
                    Z::MAX
                };
                let mut lower = [[0; POINTS]; POINTS];
                let mut upper = [[0; POINTS]; POINTS];
                for s in 0..LAST {
                    for t in s + 1..POINTS {
                        let mut lo = lows[s].min(lows[t]);
                        if c > 0 && signs[s] <= 0 && signs[t] >= 0 {
                            lo = lo.min(critical);
                        }
                        lower[s][t] = lo;
                        upper[s][t] = highs[s].max(highs[t]);
                    }
                }
                visit(a, c, residue, &lower, &upper);
            }
            c += m;
        }
    }
}

fn grid(n: Z, u: Z, m: Z, j: Z, ninv: Z, p: Z, q: Z) -> Grid {
    let ends: Vec<_> = (0..POINTS).map(|i| End::make(n, u, i)).collect();
    let mut lens = [[Z::MAX; POINTS]; POINTS];
    let mut chosen = [[None; POINTS]; POINTS];
    raw_rows(n, u, m, j, ninv, |a, c, residue, lower, upper| {
        for s in 0..LAST {
            for t in s + 1..POINTS {
                let candidate = Row {
                    a,
                    c,
                    residue,
                    lo: lower[s][t],
                    hi: upper[s][t],
                };
                if candidate.len() < lens[s][t] {
                    lens[s][t] = candidate.len();
                    chosen[s][t] = Some(candidate);
                }
            }
        }
    });
    let h = (n % m) * inverse(j, m) % m;
    let base = best(n, u, m, j, ninv);
    assert_eq!(lens[0][HALF], base.small.len());
    assert_eq!(lens[0][LAST], base.full.len());
    assert_eq!(lens[HALF][LAST], best(n, u, m, h, ninv).small.len());
    for z in [p, q] {
        if z % m == j {
            for s in 0..LAST {
                for t in s + 1..POINTS {
                    if ends[s].cmp_factor(n, z) <= 0 && ends[t].cmp_factor(n, z) >= 0 {
                        chosen[s][t].unwrap().check(n, m, z);
                    }
                }
            }
        }
    }
    Grid {
        lens,
        fixed: j == h,
    }
}

fn shortest(edges: &Cells, start: usize, end: usize) -> Z {
    let mut best = [Z::MAX; POINTS];
    best[start] = 0;
    for t in start + 1..=end {
        for s in start..t {
            best[t] = best[t].min(best[s] + edges[s][t]);
        }
    }
    best[end]
}
const METHODS: [&str; 5] = [
    "all_single",
    "pair_single",
    "midpoint_dp",
    "any_one_cut",
    "any_dp",
];
fn giant_counts(grids: &[Grid], r: Z) -> [Z; 5] {
    let mut totals = [0; 5];
    for g in grids {
        let mut e = [[0; POINTS]; POINTS];
        for (s, row) in e.iter_mut().enumerate() {
            for (t, entry) in row.iter_mut().enumerate().skip(s + 1) {
                *entry = ceildiv(g.lens[s][t], r);
            }
        }
        let left = shortest(&e, 0, HALF);
        let counts = if g.fixed {
            let two = (0..=HALF).map(|s| e[0][s] + e[s][HALF]).min().unwrap();
            [e[0][HALF], e[0][HALF], left, two, left]
        } else {
            let split = left + shortest(&e, HALF, LAST);
            let two = (0..=LAST).map(|s| e[0][s] + e[s][LAST]).min().unwrap();
            [
                e[0][HALF] + e[HALF][LAST],
                e[0][LAST],
                split,
                two,
                shortest(&e, 0, LAST),
            ]
        };
        assert!(counts[4] <= counts[2] && counts[2] <= 2 * counts[4]);
        for (total, x) in totals.iter_mut().zip(counts) {
            *total += x;
        }
    }
    totals
}
fn run(panel: usize, bits: u32, n: Z, p: Z, q: Z, m: Z) {
    let ninv = inverse(n % m, m);
    let u = 1 << (bits / 2);
    let grids: Vec<_> = (1..m)
        .filter(|&j| gcd(j, m) == 1 && j <= (n % m) * inverse(j, m) % m)
        .map(|j| grid(n, u, m, j, ninv, p, q))
        .collect();
    let mut best = [(Z::MAX, 1, 0); 5];
    let mut r = 1;
    while best.iter().any(|x| r <= x.0) {
        for (best, g) in best.iter_mut().zip(giant_counts(&grids, r)) {
            *best = (*best).min((r + g, r, g));
        }
        r += 1;
    }
    let matched = best[2].1;
    for ((name, (cost, babies, giants)), other) in
        METHODS.iter().zip(best).zip(giant_counts(&grids, matched))
    {
        println!("{panel}\t{bits}\t{n}\t{p}\t{q}\t{m}\t{name}\t{cost}\t{babies}\t{giants}\t{matched}\t{}",
            other+matched);
    }
}
pub fn measure() {
    println!("panel\tbits\tn\tp\tq\tm\tmethod\tcost\tbabies\tgiants\tmatched_babies\tmatched_cost");
    let mut seen = BTreeSet::new();
    for (panel, seed) in [0x361b471ac3520df9, 0xce2b164fe85209a7]
        .into_iter()
        .enumerate()
    {
        let mut state = seed;
        for bits in [36, 44, 48] {
            let mut count = 0;
            while count < 8 {
                let a = draw(bits / 2, &mut state);
                let b = draw(bits / 2, &mut state);
                let (p, q) = (a.min(b), a.max(b));
                let n = p * q;
                if p == q || n < 1 << (bits - 1) || !seen.insert(n) {
                    continue;
                }
                for m in [60, 105, 210] {
                    run(panel + 1, bits, n, p, q, m);
                }
                count += 1;
            }
        }
    }
}
