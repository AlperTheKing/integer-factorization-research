//! Shared residue tables for projected integer intervals, restricted to m=210.
use super::{draw, gcd, giant_counts, inverse, raw_rows, Grid, LAST, POINTS, Z};
use std::collections::{BTreeSet, HashMap};
const ELL: [usize; 3] = [3, 5, 7];
const PERIODS: [usize; 8] = [1, 3, 5, 7, 15, 21, 35, 105];

fn allows(mask: u8, k: usize) -> bool {
    (mask >> k) & 1 != 0
}
fn table(l: usize) -> u8 {
    let mut qr = 0;
    for x in 0..l {
        qr |= 1 << (x * x % l);
    }
    let nonsquare = (1..l).find(|&x| !allows(qr, x)).unwrap();
    (0..l)
        .map(|h| {
            let mut t = qr;
            for x in 0..l {
                if allows(qr, x) {
                    t |= 1 << ((h + nonsquare * x) % l);
                }
            }
            (u8::count_ones(t), h, t)
        })
        .min()
        .unwrap()
        .2
}
struct Period {
    d: usize,
    table_size: usize,
    profiles: HashMap<[u8; 3], Option<Profile>>,
}
#[derive(Clone)]
struct Profile {
    next: Vec<u8>,
    prev: Vec<u8>,
    shift: Vec<u8>,
}
impl Period {
    fn new(d: usize) -> Self {
        let table_size = (0..d)
            .filter(|&r| ELL.iter().all(|&l| d % l != 0 || allows(table(l), r % l)))
            .count();
        Self {
            d,
            table_size,
            profiles: HashMap::new(),
        }
    }
    fn profile(&mut self, mut key: [u8; 3]) -> Option<&Profile> {
        for (i, &l) in ELL.iter().enumerate() {
            if self.d % l != 0 {
                key[i] = 0;
            }
        }
        let d = self.d;
        self.profiles
            .entry(key)
            .or_insert_with(|| {
                let mut shifts = [0u8; 3];
                for (i, &l) in ELL.iter().enumerate() {
                    if d % l != 0 {
                        continue;
                    }
                    let t = table(l);
                    for h in 0..l {
                        if (0..l).all(|r| !allows(key[i], r) || allows(t, (r + l - h) % l)) {
                            shifts[i] |= 1 << h;
                        }
                    }
                    if shifts[i] == 0 {
                        return None;
                    }
                }
                let lifted = |mask: [u8; 3], r: usize| {
                    ELL.iter()
                        .enumerate()
                        .all(|(i, &l)| d % l != 0 || allows(mask[i], r % l))
                };
                let off = |mask: [u8; 3], back: bool| -> Vec<u8> {
                    (0..d)
                        .map(|r| {
                            (0..d)
                                .find(|&a| {
                                    lifted(mask, if back { (r + d - a) % d } else { (r + a) % d })
                                })
                                .unwrap() as u8
                        })
                        .collect()
                };
                Some(Profile {
                    next: off(key, false),
                    prev: off(key, true),
                    shift: off(shifts, true),
                })
            })
            .as_ref()
    }
}
impl Profile {
    fn span(&self, lo: Z, hi: Z, d: Z) -> Z {
        if lo > hi {
            return 0;
        }
        let first = lo + Z::from(self.next[lo.rem_euclid(d) as usize]);
        let last = hi - Z::from(self.prev[hi.rem_euclid(d) as usize]);
        if first > last {
            return 0;
        }
        last - first + 1 + Z::from(self.shift[first.rem_euclid(d) as usize])
    }
}

fn for_orbit(n: Z, u: Z, m: Z, j: Z, ninv: Z, p: Z, q: Z, periods: &mut [Period]) -> Vec<Grid> {
    let h = n % m * inverse(j, m) % m;
    let d2 = m * m;
    let mut out: Vec<_> = periods
        .iter()
        .map(|_| Grid {
            lens: [[Z::MAX; POINTS]; POINTS],
            fixed: j == h,
        })
        .collect();
    // Only these few lifts are necessary; the mod-m derivative vanishes on the entire class.
    let prepare = |j: Z| -> Vec<Vec<(Z, Z)>> {
        ELL.iter()
            .map(|&l| {
                let modulus = d2 * l as Z;
                (0..l)
                    .map(|i| {
                        let x = j + m * i as Z;
                        (x, n % modulus * inverse(x, modulus) % modulus)
                    })
                    .collect()
            })
            .collect()
    };
    let lifts = prepare(j);
    let dual = prepare(h);
    let image = |points: &[(Z, Z)], a: Z, c: Z, z: Z, l: usize| {
        points.iter().fold(0, |mask, &(x, y)| {
            let delta = (a * x + c * y - z).rem_euclid(d2 * l as Z);
            assert_eq!(delta % d2, 0);
            mask | (1u8 << (delta / d2))
        })
    };
    raw_rows(n, u, m, j, ninv, |a, c, z, low, high| {
        for sign in [1, -1] {
            let zs = (sign * z).rem_euclid(d2);
            let correction = (sign * z - zs) / d2;
            let mut local = [0; 3];
            for (i, &l) in ELL.iter().enumerate() {
                local[i] = image(&lifts[i], sign * a, sign * c, zs, l);
                assert_eq!(local[i], image(&dual[i], sign * c, sign * a, zs, l));
                for x in [p, q] {
                    if x % m == j {
                        let actual = (sign * (a * x + c * (n / x)) - zs) / d2;
                        assert!(allows(local[i], actual.rem_euclid(l as Z) as usize));
                    }
                }
            }
            for (grid, period) in out.iter_mut().zip(&mut *periods) {
                let d = period.d as Z;
                if let Some(mask) = period.profile(local) {
                    for s in 0..LAST {
                        for t in s + 1..POINTS {
                            let (lo, hi) = if sign == 1 {
                                (low[s][t], high[s][t])
                            } else {
                                (correction - high[s][t], correction - low[s][t])
                            };
                            grid.lens[s][t] = grid.lens[s][t].min(mask.span(lo, hi, d));
                        }
                    }
                }
            }
        }
    });
    assert!(out.iter().all(|g| g.lens[0][LAST] != Z::MAX));
    out
}
fn run(panel: usize, bits: u32, n: Z, p: Z, q: Z, periods: &mut [Period]) {
    let m = 210;
    let u = 1 << (bits / 2);
    let ninv = inverse(n % m, m);
    let mut grids: Vec<Vec<Grid>> = periods.iter().map(|_| vec![]).collect();
    for j in 1..m {
        if gcd(j, m) == 1 && j <= n % m * inverse(j, m) % m {
            for (gs, g) in grids
                .iter_mut()
                .zip(for_orbit(n, u, m, j, ninv, p, q, periods))
            {
                gs.push(g);
            }
        }
    }
    for (gs, period) in grids.iter().zip(periods) {
        let d = period.d as Z;
        let size = period.table_size as Z;
        let mut best = [(Z::MAX, 0, 0); 2];
        let mut steps = 1;
        while best.iter().any(|b| steps * size <= b.0) {
            let g = giant_counts(gs, steps * d);
            for (result, giants) in best.iter_mut().zip([g[2], g[4]]) {
                *result = (*result).min((steps * size + giants, steps, giants));
            }
            steps += 1;
        }
        let matched = giant_counts(gs, best[0].1 * d);
        let matched_cost = best[0].1 * size + matched[4];
        println!("{panel}\t{bits}\t{n}\t{p}\t{q}\t{m}\t{d}\t{size}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{matched_cost}",
            best[0].0,best[0].1*d,best[0].1*size,best[0].2,best[1].0,best[1].1*d,best[1].1*size);
    }
}
pub fn measure() {
    println!("panel\tbits\tn\tp\tq\tm\tperiod\tresidues\tmidpoint_cost\tmidpoint_span\tmidpoint_babies\tmidpoint_giants\torbit_cost\torbit_span\torbit_babies\torbit_matched_cost");
    let mut seen = BTreeSet::new();
    let mut periods: Vec<_> = PERIODS.iter().map(|&d| Period::new(d)).collect();
    for (panel, seed) in [0x9405aa314ccdae93, 0xc26137dc857ea31d]
        .into_iter()
        .enumerate()
    {
        let mut state = seed;
        for bits in [36, 44, 48] {
            let mut count = 0;
            while count < 4 {
                let a = draw(bits / 2, &mut state);
                let b = draw(bits / 2, &mut state);
                let (p, q) = (a.min(b), a.max(b));
                let n = p * q;
                if p == q || n < 1 << (bits - 1) || !seen.insert(n) {
                    continue;
                }
                run(panel + 1, bits, n, p, q, &mut periods);
                count += 1;
            }
        }
    }
}

pub fn audit() {
    let mut checked = 0;
    for d in PERIODS {
        let mut period = Period::new(d);
        for leading in [0usize, 1, 2, 4, 5] {
            for shift in [0usize, 1, 7] {
                let mut images = [0; 3];
                for (i, &l) in ELL.iter().enumerate() {
                    for x in 0..l {
                        images[i] |= 1 << ((leading * x * x + x + shift) % l);
                    }
                }
                let Some(profile) = period.profile(images) else {
                    continue;
                };
                let admissible = |r: Z| {
                    ELL.iter().enumerate().all(|(i, &l)| {
                        d % l != 0 || allows(images[i], r.rem_euclid(l as Z) as usize)
                    })
                };
                let shared = |r: Z| {
                    ELL.iter()
                        .all(|&l| d % l != 0 || allows(table(l), r.rem_euclid(l as Z) as usize))
                };
                let translates: Vec<_> = (0..d as Z)
                    .filter(|&h| (0..d as Z).all(|r| !admissible(r) || shared(r - h)))
                    .collect();
                assert!(!translates.is_empty());
                for lo in [-150, -54, -9, -1, 0, 3, 24, 111] {
                    for len in [0, 1, 2, 17, 121] {
                        let hi = lo + len - 1;
                        let vals: Vec<_> = (lo..=hi).filter(|&x| admissible(x)).collect();
                        for blocks in [1, 2] {
                            let r = (d * blocks) as Z;
                            let brute = (0..r)
                                .filter(|h| translates.contains(&(h % d as Z)))
                                .map(|h| {
                                    vals.iter()
                                        .map(|&k| (k - h).div_euclid(r))
                                        .collect::<BTreeSet<_>>()
                                        .len() as Z
                                })
                                .min()
                                .unwrap();
                            assert_eq!(brute, super::ceildiv(profile.span(lo, hi, d as Z), r));
                            checked += 1;
                        }
                    }
                }
            }
        }
    }
    eprintln!("verified {checked} translated baby-table tilings by exhaustive shifts");
}
