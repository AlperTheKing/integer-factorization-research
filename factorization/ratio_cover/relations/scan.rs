// The input is an odd semiprime of at most 60 bits. Intermediate products use u128.
const BASE: [u64; 14] = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43];
const LIMIT: usize = 512;
const BUCKETS: usize = 1024;
const NONE: u16 = u16::MAX;

const fn residue_masks() -> [u64; BASE.len()] {
    let mut masks = [0; BASE.len()];
    let mut i = 0;
    while i < BASE.len() {
        let p = BASE[i];
        let mut x = 1;
        while x < p {
            masks[i] |= 1 << ((x * x) % p);
            x += 1;
        }
        i += 1;
    }
    masks
}
const SQUARES: [u64; BASE.len()] = residue_masks();

#[derive(Clone, Copy, PartialEq)]
pub enum Mode {
    Direct,
    Equal,
    Character,
}

#[derive(Clone, Copy, Default)]
struct Row {
    x: u64,
    y: u64,
    parity: u16,
}

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn root(n: u128) -> u64 {
    let mut r = (n as f64).sqrt() as u64;
    while u128::from(r) * u128::from(r) > n {
        r -= 1;
    }
    while u128::from(r + 1) * u128::from(r + 1) <= n {
        r += 1;
    }
    r
}

fn mul(a: u64, b: u64, n: u64) -> u64 {
    ((u128::from(a) * u128::from(b)) % u128::from(n)) as u64
}

fn split(n: u64, x: u64, y: u64) -> Option<u64> {
    for d in [x.abs_diff(y), x + y] {
        let f = gcd(d, n);
        if 1 < f && f < n {
            return Some(f);
        }
    }
    None
}

fn peel(mut residual: u64, x: u64) -> (Row, u64) {
    let mut row = Row { x, y: 1, parity: 0 };
    for (i, &p) in BASE.iter().enumerate() {
        while residual % p == 0 {
            residual /= p;
            let mask = 1 << i;
            if row.parity & mask != 0 {
                row.y *= p;
            }
            row.parity ^= mask;
        }
    }
    (row, residual)
}

// A positive rational square unit has trivial character at every odd base prime.
fn signature(residual: u64) -> u64 {
    let mut key = residual & 7;
    for i in 1..BASE.len() {
        key = (key << 1) | ((SQUARES[i] >> (residual % BASE[i])) & 1);
    }
    key
}

fn combine(a: Row, b: Row, n: u64) -> Row {
    let mut y = mul(a.y, b.y, n);
    let mut common = a.parity & b.parity;
    while common != 0 {
        let i = common.trailing_zeros() as usize;
        y = mul(y, BASE[i], n);
        common &= common - 1;
    }
    Row {
        x: mul(a.x, b.x, n),
        y,
        parity: a.parity ^ b.parity,
    }
}

struct Representative {
    key: u64,
    cofactor: u64,
    row: Row,
    next: u16,
}

#[derive(Default, Clone, Copy)]
pub struct Outcome {
    pub factor: Option<u64>,
    pub stage: &'static str,
    pub index: usize,
    pub different_pairs: usize,
    pub classes: usize,
}

struct Relations {
    heads: [u16; BUCKETS],
    reps: Vec<Representative>,
    basis: [Option<Row>; BASE.len()],
}

impl Relations {
    fn new() -> Self {
        Self {
            heads: [NONE; BUCKETS],
            reps: Vec::with_capacity(LIMIT),
            basis: [None; BASE.len()],
        }
    }

    fn cancel_cofactor(
        &mut self,
        mut row: Row,
        c: u64,
        mode: Mode,
        n: u64,
        stats: &mut Outcome,
    ) -> Option<Row> {
        let s = root(c as u128);
        if s * s == c {
            row.y = mul(row.y, s, n);
            return Some(row);
        }
        let key = if mode == Mode::Character {
            signature(c)
        } else {
            c
        };
        let bucket = (key.wrapping_mul(0x9e3779b97f4a7c15) >> (64 - BUCKETS.ilog2())) as usize;
        let mut pos = self.heads[bucket];
        while pos != NONE {
            let other = &self.reps[usize::from(pos)];
            pos = other.next;
            if key != other.key {
                continue;
            }
            let scale = if c == other.cofactor {
                c
            } else {
                let product = u128::from(c) * u128::from(other.cofactor);
                let r = root(product);
                if u128::from(r) * u128::from(r) != product {
                    continue;
                }
                stats.different_pairs += 1;
                r
            };
            let mut pair = combine(row, other.row, n);
            pair.y = mul(pair.y, scale, n);
            return Some(pair);
        }
        let next = self.heads[bucket];
        self.heads[bucket] = self.reps.len() as u16;
        self.reps.push(Representative {
            key,
            cofactor: c,
            row,
            next,
        });
        stats.classes = self.reps.len();
        None
    }

    fn eliminate(&mut self, mut row: Row, n: u64) -> Option<u64> {
        while row.parity != 0 {
            let pivot = row.parity.trailing_zeros() as usize;
            if let Some(old) = self.basis[pivot] {
                row = combine(row, old, n);
            } else {
                self.basis[pivot] = Some(row);
                return None;
            }
        }
        split(n, row.x, row.y)
    }
}

pub fn scan(n: u64, mode: Mode) -> Outcome {
    assert!(n > 1 && n < (1 << 60) && n % 2 == 1);
    let mut result = Outcome {
        stage: "miss",
        ..Outcome::default()
    };
    let mut state = (mode != Mode::Direct).then(Relations::new);
    for i in 1..=LIMIT {
        result.index = i;
        let target = (480 * i) as u128 * u128::from(n);
        let x = root(target - 1) + 1;
        let residual = u64::try_from(u128::from(x) * u128::from(x) - target).unwrap();
        let y = root(residual as u128);
        if y * y == residual {
            if let Some(f) = split(n, x, y) {
                result.factor = Some(f);
                result.stage = "square";
                return result;
            }
            if residual == 0 {
                continue;
            }
        }
        if let Some(state) = &mut state {
            let (row, c) = peel(residual, x);
            if let Some(rel) = state.cancel_cofactor(row, c, mode, n, &mut result) {
                if let Some(f) = state.eliminate(rel, n) {
                    result.factor = Some(f);
                    result.stage = "relation";
                    return result;
                }
            }
        }
    }
    result
}

pub fn validate() {
    for d in 1u64..=4096 {
        for s in 1u64..=32 {
            let (_, a) = peel(d, 1);
            let (_, b) = peel(d * s * s, 1);
            assert_eq!(signature(a), signature(b));
        }
    }
    let mut values = Vec::new();
    for k in 1u64..=4096 {
        let (_, c) = peel(k, 1);
        let mut t = c;
        let mut sf = 1;
        let mut p = 2;
        while p * p <= t {
            let mut odd = false;
            while t % p == 0 {
                t /= p;
                odd = !odd;
            }
            if odd {
                sf *= p;
            }
            p += 1;
        }
        values.push((c, sf * t));
    }
    for (a, sa) in &values {
        for (b, sb) in &values {
            let v = u128::from(*a) * u128::from(*b);
            let r = root(v) as u128;
            assert_eq!(r * r == v, sa == sb);
        }
    }
    println!("Checked 131072 square scalings and 16777216 cofactor pairs");
}
