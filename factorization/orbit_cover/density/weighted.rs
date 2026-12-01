// This module includes the original production kernel so every timed search shares its code.
include!("../bench/extension.rs");

const MODULUS: i64 = 630;
const PERIOD: usize = 64 * 315;

fn binary_counts() -> [[usize; 64]; 2] {
    let mut square = [false; 64];
    for x in 0..64 {
        square[x * x % 64] = true;
    }
    let mut counts = [[0; 64]; 2];
    for (parity, row) in counts.iter_mut().enumerate() {
        for (product, slot) in row.iter_mut().enumerate() {
            *slot = (0..64)
                .filter(|t| {
                    let s = parity + 2 * t;
                    square[(s * s + 64 - product) & 63]
                })
                .count();
        }
    }
    counts
}

fn local_count(a: i64, c: i64, slope: i64, n8: i64, binary: &[[usize; 64]; 2]) -> usize {
    let parity = ((a + c * n8) / 2).rem_euclid(2) as usize;
    let binary_count = binary[parity][(a * c * n8).rem_euclid(64) as usize];
    let at_nine = if a % 3 != 0 {
        4
    } else if a % 9 == 0 {
        9
    } else if ((a / 3) * slope - c / 3).rem_euclid(MODULUS) == 0 {
        3
    } else {
        9
    };
    let at_five = if a % 5 == 0 { 5 } else { 3 };
    let at_seven = if a % 7 == 0 { 7 } else { 4 };
    binary_count * at_nine * at_five * at_seven
}

pub struct Weighted {
    branches: [Cached<630, 1>; 4],
}
impl Weighted {
    pub fn new() -> Self {
        let counts = binary_counts();
        let units: Vec<_> = (1..MODULUS)
            .filter(|j| gcd(*j as u64, MODULUS as u64) == 1)
            .map(|j| (j, inverse(j, MODULUS * MODULUS)))
            .collect();
        let branches = std::array::from_fn(|branch| {
            let n8 = (2 * branch + 1) as i64;
            let mut choices = vec![Coeff::default(); 2 * BINS * MODULUS as usize];
            for &(slope, _) in &units {
                let mut best = vec![(f64::INFINITY, i64::MAX, i64::MAX); 2 * BINS];
                for a in 1..MODULUS {
                    let pos = a * slope % MODULUS;
                    for c in [pos, pos - MODULUS] {
                        let count = local_count(a, c, slope, n8, &counts);
                        let cost = (count + PERIOD / 16) as f64;
                        for (i, key) in best.iter_mut().enumerate() {
                            let bin = i % BINS;
                            let low = (0.5 + (bin as f64 + 0.5) / (2 * BINS) as f64).sqrt();
                            let high = if i < BINS { 1. } else { 1. / low };
                            let trial = (midpoint_width(a, c, low, high) * cost, a.max(c.abs()), a);
                            if trial < *key {
                                *key = trial;
                                choices[i * MODULUS as usize + slope as usize] = Coeff { a, c };
                            }
                        }
                    }
                }
            }
            let mut plans = vec![Vec::new(); MODULUS as usize * BINS];
            for &(n0, inv) in &units {
                for bin in 0..BINS {
                    let row = &mut plans[n0 as usize * BINS + bin];
                    for &(j, ji) in &units {
                        let dual = n0 * (ji % MODULUS) % MODULUS;
                        if dual < j {
                            continue;
                        }
                        let fixed = dual == j;
                        let slope = (j * j % MODULUS) * (inv % MODULUS) % MODULUS;
                        let Coeff { a, c } = choices[(usize::from(!fixed) * BINS + bin)
                            * MODULUS as usize
                            + slope as usize];
                        row.push(Plan {
                            a: a as i16,
                            c: c as i16,
                            aj: (a * j) as i32,
                            ci: (c * ji).rem_euclid(MODULUS * MODULUS) as i32,
                            fixed,
                        });
                    }
                    row.shrink_to_fit();
                }
            }
            Cached {
                plans,
                odd: masks::<315>(0),
                binary: masks::<64>((MODULUS * MODULUS) & 63),
            }
        });
        Self { branches }
    }
    pub fn bytes(&self) -> usize {
        self.branches.iter().map(|b| b.bytes()).sum()
    }
    pub fn solve(&self, n: u64, filter: bool) -> (Option<u64>, Stats) {
        self.branches[((n & 7) / 2) as usize].solve(n, filter)
    }
}
pub fn audit_law() {
    let mut sq64 = [false; 64];
    let mut sq315 = [false; 315];
    for j in 0..64 {
        sq64[j * j % 64] = true;
    }
    for j in 0..315 {
        sq315[j * j % 315] = true;
    }
    let binary = binary_counts();
    let mut checked = 0;
    let mut state = 3842379150816941207u64;
    let mut random = || {
        state = state
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        state ^ (state >> 29)
    };
    while checked < 8192 {
        let n = (random() % ((1u64 << 38) - 1) + (1u64 << 39)) as i64 | 1;
        let j = (random() % 630) as i64;
        if gcd(n as u64, 630) != 1 || gcd(j as u64, 630) != 1 {
            continue;
        }
        let slope = j * j * inverse(n % 630, 630) % 630;
        let a = 1 + (random() % 629) as i64;
        let c = a * slope % 630 - 630 * (random() % 2) as i64;
        let ji = inverse(j, 630 * 630);
        let s0 = (a * j + c * ((n % (630 * 630)) * ji % (630 * 630))).rem_euclid(630 * 630);
        let val = s0 * s0 - 4 * a * c * n;
        assert_eq!(val % (630 * 630), 0);
        let d = val / (630 * 630);
        let residue = |t: i64| d + 2 * s0 * t + 630 * 630 * t * t;
        let two = (0..64)
            .filter(|&t| sq64[residue(t).rem_euclid(64) as usize])
            .count();
        let odd = (0..315)
            .filter(|&t| sq315[residue(t).rem_euclid(315) as usize])
            .count();
        assert_eq!(
            two * odd,
            local_count(a, c, slope, n & 7, &binary),
            "{a} {c} {j} {n}"
        );
        if checked < 64 {
            let full = (0..PERIOD as i64)
                .filter(|&t| {
                    let v = residue(t);
                    sq64[v.rem_euclid(64) as usize] && sq315[v.rem_euclid(315) as usize]
                })
                .count();
            assert_eq!(full, two * odd);
        }
        checked += 1;
    }
    println!("{checked} exact local counts, including 64 full CRT periods");
}
