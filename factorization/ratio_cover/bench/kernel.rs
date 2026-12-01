use std::sync::OnceLock;

pub const BUDGET: usize = 512;
const MAX_K: usize = 131_072;
const GROUPS: usize = 16;
const fn square_bits() -> u64 {
    let (mut i, mut mask) = (0, 0u64);
    while i < 64 {
        mask |= 1 << ((i * i) & 63);
        i += 1;
    }
    mask
}
const SQ64: u64 = square_bits();

fn admissible(kn: usize, s: usize) -> bool {
    ((s + kn) & 1) == 1 && ((SQ64 >> ((s * s + 64 - (4 * kn % 64)) & 63)) & 1) != 0
}
pub fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
#[derive(Clone, Copy)]
struct Row {
    k: u32,
    root: f64,
}
impl Row {
    fn new(k: usize) -> Self {
        Self {
            k: k as u32,
            root: (k as f64).sqrt(),
        }
    }
}
pub struct Tables {
    forward: [[u8; 64]; 16],
    ranked: Vec<Vec<Row>>,
    sequential: Vec<Row>,
    hart: Vec<Row>,
    stride: Vec<Row>,
}
impl Tables {
    pub fn new() -> Self {
        let mut forward = [[0; 64]; 16];
        let mut back = [[0; 64]; 16];
        for kn in 0..16 {
            for s in 0..64 {
                forward[kn][s] = (0..64).find(|&g| admissible(kn, (s + g) & 63)).unwrap() as u8;
                back[kn][s] = (1..=64)
                    .find(|&g| admissible(kn, (s + 64 - g) & 63))
                    .unwrap();
            }
        }
        let inverse: Vec<usize> = (0..64)
            .map(|u| (0..64).find(|v| (u * v) % 64 == 1).unwrap_or(0))
            .collect();
        let scaled_root: Vec<u64> = (0..=64).map(|g| ((g as u64) << 20).isqrt()).collect();
        let fourth_root: Vec<u64> = (0..=MAX_K)
            .map(|k| ((k as u64) << 40).isqrt().isqrt())
            .collect();
        let mut ranked = Vec::new();
        for n in (1..64).step_by(2) {
            // Store each contribution in the narrowest bin containing its ratio.
            let mut score = vec![vec![0u64; MAX_K + 1]; GROUPS];
            for b in 1..=MAX_K.isqrt() {
                for a in b..=(2 * b).min(MAX_K / b) {
                    if gcd(a as u64, b as u64) != 1 {
                        continue;
                    }
                    let last = ((64 * b / a).saturating_sub(1) / 2).min(31);
                    if last < 16 {
                        continue;
                    }
                    let k = a * b;
                    let gap = &back[(k * n) & 15];
                    let sum: u64 = (1..64)
                        .step_by(2)
                        .map(|u| {
                            let residue = (a * u + b * n * inverse[u]) & 63;
                            scaled_root[gap[residue]]
                        })
                        .sum();
                    score[last - 16][k] += if a == b { sum } else { 2 * sum };
                }
            }
            let mut bands = Vec::new();
            let mut accum = vec![0u64; MAX_K + 1];
            for row in score.iter().rev() {
                let mut choices = Vec::new();
                for k in 1..=MAX_K {
                    accum[k] += row[k];
                    choices.push(((accum[k] << 20) / fourth_root[k], k));
                }
                let cmp = |a: &(u64, usize), b: &(u64, usize)| b.0.cmp(&a.0).then(a.1.cmp(&b.1));
                choices.select_nth_unstable_by(BUDGET, cmp);
                choices.truncate(BUDGET);
                choices.sort_unstable_by(cmp);
                #[cfg(legacy_rows)]
                let menu = choices.into_iter().map(|(_, k)| Row::new(k)).collect();
                // The larger temporary ranking must not be recycled as the final menu.
                #[cfg(not(legacy_rows))]
                let menu = choices.iter().map(|&(_, k)| Row::new(k)).collect();
                bands.push(menu);
            }
            ranked.extend(bands.into_iter().rev());
        }
        Self {
            forward,
            ranked,
            sequential: (1..=BUDGET).map(Row::new).collect(),
            hart: (1..=BUDGET).map(|k| Row::new(120 * k)).collect(),
            stride: (1..=BUDGET).map(|k| Row::new(315 * k)).collect(),
        }
    }
    pub fn bytes(&self) -> usize {
        self.forward.len() * 64
            + (self.ranked.iter().map(Vec::len).sum::<usize>() + 3 * BUDGET)
                * std::mem::size_of::<Row>()
    }
    pub fn inventory(&self) -> (usize, u64) {
        let mut hash = 0u64;
        let mut capacity = 0usize;
        for menu in self
            .ranked
            .iter()
            .chain([&self.sequential, &self.hart, &self.stride])
        {
            capacity += menu.capacity() * std::mem::size_of::<Row>();
            for entry in menu {
                hash = hash.rotate_left(11) ^ u64::from(entry.k) ^ entry.root.to_bits();
            }
        }
        (capacity + 1024, hash)
    }
    pub fn global() -> &'static Self {
        static TABLES: OnceLock<Tables> = OnceLock::new();
        TABLES.get_or_init(Self::new)
    }
    fn rows(&self, n: u64, arm: usize) -> (&[Row], bool) {
        let band = ((n >> (n.ilog2() - 4)) & 15) as usize;
        match arm {
            0 | 1 => (
                &self.ranked[(((n & 63) / 2) as usize) * GROUPS + band],
                true,
            ),
            2 | 3 => (&self.sequential, true),
            4 | 5 => (&self.hart, false),
            6 => (&self.stride, true),
            _ => unreachable!(),
        }
    }
    pub fn search(&self, n: u64, arm: usize) -> (Option<u64>, usize) {
        let limit = if matches!(arm, 0 | 2 | 4) {
            128
        } else {
            BUDGET
        };
        let (rows, wheel) = self.rows(n, arm);
        let scale = 2. * (n as f64).sqrt();
        for (pos, &row) in rows[..limit].iter().enumerate() {
            if let Some(d) = self.test(n, scale, row, wheel) {
                return (Some(d), pos + 1);
            }
        }
        (None, limit)
    }
    fn candidate(&self, n: u64, scale: f64, row: Row, wheel: bool) -> (u64, u64) {
        let k = row.k as u64;
        let product = 4 * (k as u128) * (n as u128);
        let mut s = (scale * row.root) as u64;
        // The floating estimate is only a starting value. Both boundaries are exact.
        while (s as u128) * (s as u128) < product {
            s += 1
        }
        while s > 0 && ((s - 1) as u128) * ((s - 1) as u128) >= product {
            s -= 1
        }
        if wheel {
            s += self.forward[((k * (n & 15)) & 15) as usize][(s & 63) as usize] as u64;
        }
        let delta = (s as u128) * (s as u128) - product;
        // Under n < 2^60, k<=161280, upward spacing <=64, delta fits u64.
        (s, u64::try_from(delta).unwrap())
    }
    fn test(&self, n: u64, scale: f64, row: Row, wheel: bool) -> Option<u64> {
        let (s, delta) = self.candidate(n, scale, row, wheel);
        if (SQ64 >> (delta & 63)) & 1 == 0 {
            return None;
        }
        let guess = (delta as f64).sqrt() as u64;
        let y = if guess * guess == delta {
            guess
        } else if (guess + 1) * (guess + 1) == delta {
            guess + 1
        } else {
            return None;
        };
        for val in [s - y, s + y] {
            let d = gcd(val, n);
            if d > 1 && d < n {
                return Some(d);
            }
        }
        None
    }
    pub fn check(&self) {
        let mut count = 0;
        let mut state = 0xdd104baf0e2c39ddu64;
        for n in (65..4096).step_by(2).map(|x| x as u64).chain(
            [1u64 << 40, 1 << 48, 1 << 56, 1 << 60]
                .into_iter()
                .flat_map(|boundary| (1..100).step_by(2).map(move |i| boundary - i)),
        ) {
            for arm in [1, 3, 5, 6] {
                let (rows, wheel) = self.rows(n, arm);
                for _ in 0..12 {
                    state ^= state << 13;
                    state ^= state >> 7;
                    state ^= state << 17;
                    let row = rows[(state as usize) % BUDGET];
                    let product = 4 * (row.k as u128) * n as u128;
                    let root = product.isqrt();
                    let mut s = (root + u128::from(root * root != product)) as u64;
                    while wheel
                        && !admissible(((row.k as u64 * (n & 15)) & 15) as usize, (s & 63) as usize)
                    {
                        s += 1
                    }
                    let delta = (s as u128 * s as u128 - product) as u64;
                    assert_eq!(
                        self.candidate(n, 2. * (n as f64).sqrt(), row, wheel),
                        (s, delta)
                    );
                    let y = delta.isqrt();
                    let expected = if y * y == delta {
                        [s - y, s + y]
                            .into_iter()
                            .map(|v| gcd(v, n))
                            .find(|&d| d > 1 && d < n)
                    } else {
                        None
                    };
                    assert_eq!(self.test(n, 2. * (n as f64).sqrt(), row, wheel), expected);
                    count += 1;
                }
            }
        }
        println!(
            "{} individual first entries checked against exact integer roots and individual gcds",
            count
        );
    }
}
