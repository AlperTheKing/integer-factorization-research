//! Bounded scalar comparison of two factorizations of an offset z=iM+jQ.
use std::sync::OnceLock;

const W: u32 = 1440;
const Q: u32 = 77;
type Word = u128;

fn gcd(mut a: u32, mut b: u32) -> u32 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

// Exact residue sums, including nonunits. The same table serves every unit scale.
struct Wheel {
    modulus: u32,
    index: Vec<u32>,
    values: Vec<u16>,
}

impl Wheel {
    fn new(m: u32) -> Self {
        let stride = (m as usize).div_ceil(64);
        let mut bits = vec![0u64; m as usize * stride];
        let step = if m % 2 == 0 { 2 } else { 1 };
        let first = if m % 2 == 0 { 1 } else { 0 };
        for x in (first..m).step_by(step) {
            for y in (x..m).step_by(step) {
                let n = x * y % m;
                let j = ((x + y) % m) as usize;
                bits[n as usize * stride + j / 64] |= 1u64 << (j % 64);
            }
        }
        let mut index = Vec::with_capacity(m as usize + 1);
        let mut values = Vec::new();
        for group in bits.chunks_exact(stride) {
            index.push(values.len() as u32);
            for (i, &mask) in group.iter().enumerate() {
                let mut flags = mask;
                while flags != 0 {
                    values.push((64 * i + flags.trailing_zeros() as usize) as u16);
                    flags &= flags - 1;
                }
            }
        }
        index.push(values.len() as u32);
        values.shrink_to_fit();
        Self {
            modulus: m,
            index,
            values,
        }
    }
    fn residues(&self, n: Word) -> &[u16] {
        let k = (n % Word::from(self.modulus)) as usize;
        &self.values[self.index[k] as usize..self.index[k + 1] as usize]
    }
    fn offsets(&self, n: Word, origin: u64, scale: u32) -> Vec<u32> {
        // (x+y)/scale is a factor sum at product n/scale^2.
        let m = self.modulus;
        let inv = inverse(scale % m, m);
        let scaled = ((n % Word::from(m)) as u32 * inv % m) * inv % m;
        let set = self.residues(Word::from(scaled));
        let shift = (origin % u64::from(m)) as u32 * inv % m;
        let b = set.partition_point(|&s| u32::from(s) < shift);
        set[b..]
            .iter()
            .map(|&s| u32::from(s) - shift)
            .chain(
                set[..b]
                    .iter()
                    .map(|&s| u32::from(s) + self.modulus - shift),
            )
            .collect()
    }
    fn bytes(&self) -> usize {
        self.index.capacity() * 4 + self.values.capacity() * 2 + std::mem::size_of::<Self>()
    }
}

fn inverse(x: u32, m: u32) -> u32 {
    if m == 1 {
        return 0;
    }
    let (mut a, mut b) = (m as i32, x as i32);
    let (mut s, mut t) = (0, 1);
    while b != 0 {
        let k = a / b;
        (a, b) = (b, a - k * b);
        (s, t) = (t, s - k * t);
    }
    assert_eq!(a, 1);
    s.rem_euclid(m as i32) as u32
}

fn wheel(m: u32) -> &'static Wheel {
    static WHEEL: OnceLock<Wheel> = OnceLock::new();
    static ONE: OnceLock<Wheel> = OnceLock::new();
    static SEVEN: OnceLock<Wheel> = OnceLock::new();
    static ELEVEN: OnceLock<Wheel> = OnceLock::new();
    static BOTH: OnceLock<Wheel> = OnceLock::new();
    let slot = match m {
        W => &WHEEL,
        1 => &ONE,
        7 => &SEVEN,
        11 => &ELEVEN,
        Q => &BOTH,
        _ => unreachable!(),
    };
    slot.get_or_init(|| Wheel::new(m))
}

#[no_mangle]
pub extern "C" fn split_prepare(variant: u32) -> usize {
    let moduli: &[u32] = match variant {
        0 => &[1, W],
        1 | 2 => &[1, W, Q],
        3 | 4 => &[1, W, 7, 11, Q],
        _ => return 0,
    };
    moduli.iter().map(|&m| wheel(m).bytes()).sum()
}

// Two-limb Montgomery reduction. The explicit 104-bit limit leaves room for each carry.
#[derive(Clone, Copy)]
struct Mod {
    n: Word,
    inv: u64,
    one: Word,
}
impl Mod {
    fn new(n: Word) -> Self {
        let mut v = 1u64;
        for _ in 0..6 {
            v = v.wrapping_mul(2u64.wrapping_sub((n as u64).wrapping_mul(v)));
        }
        Self {
            n,
            inv: v.wrapping_neg(),
            one: n.wrapping_neg() % n,
        }
    }
    #[inline(always)]
    fn mul(self, x: Word, y: Word) -> Word {
        let lo = self.n as u64;
        let hi = self.n >> 64;
        let mut t = 0;
        for limb in [y as u64, (y >> 64) as u64] {
            let low = Word::from(x as u64) * Word::from(limb) + Word::from(t as u64);
            let high = (x >> 64) * Word::from(limb) + (low >> 64) + (t >> 64);
            let f = (low as u64).wrapping_mul(self.inv);
            let carry = (Word::from(f) * Word::from(lo) + Word::from(low as u64)) >> 64;
            t = high + Word::from(f) * hi + carry;
        }
        if t >= self.n {
            t - self.n
        } else {
            t
        }
    }
    #[inline]
    fn divide(self, mut x: Word, mut gap: u32) -> Word {
        while gap > 0 {
            let g = gap.min(24);
            let f = (x as u64).wrapping_mul(self.inv) & ((1u64 << g) - 1);
            x = (x + Word::from(f) * self.n) >> g;
            gap -= g;
        }
        x
    }
    fn power_two(self, exp: i128) -> Word {
        let e = exp.unsigned_abs();
        let mut val = self.one;
        for bit in (0..(128 - e.leading_zeros())).rev() {
            val = self.mul(val, val);
            if (e >> bit) & 1 != 0 {
                val = if exp < 0 {
                    self.divide(val, 1)
                } else {
                    let v = val + val;
                    if v >= self.n {
                        v - self.n
                    } else {
                        v
                    }
                };
            }
        }
        val
    }
}

fn sqrt_floor(n: Word) -> u64 {
    let mut r = (n as f64).sqrt() as u64;
    while Word::from(r) * Word::from(r) > n {
        r -= 1;
    }
    while Word::from(r + 1) * Word::from(r + 1) <= n {
        r += 1;
    }
    r
}

fn verify(n: Word, s: u64) -> Option<u64> {
    let delta = Word::from(s) * Word::from(s) - 4 * n;
    let root = sqrt_floor(delta);
    if root as u128 * root as u128 != delta || (s ^ root) & 1 != 0 {
        return None;
    }
    let p = (s - root) / 2;
    (p > 1 && Word::from(p) * Word::from(s - p) == n).then_some(p)
}

// One 64-bit slot per open-addressed entry. An equal tag schedules an exact
// discriminant check; losing residue bits can cause extra checks but cannot remove a hit.
struct Table {
    slots: Vec<u64>,
}
impl Table {
    fn new(n: usize) -> Self {
        Self {
            slots: vec![0; (2 * n).next_power_of_two()],
        }
    }
    #[inline(always)]
    fn hash(x: Word) -> u64 {
        let mut h = x as u64 ^ ((x >> 64) as u64).wrapping_mul(0x9e3779b97f4a7c15);
        h ^= h >> 33;
        h = h.wrapping_mul(0xff51afd7ed558ccd);
        h ^ (h >> 32)
    }
    fn insert(&mut self, x: Word, j: u32) {
        let h = Self::hash(x);
        let mask = self.slots.len() - 1;
        let mut pos = h as usize & mask;
        while self.slots[pos] != 0 {
            pos = (pos + 1) & mask;
        }
        self.slots[pos] = (h & 0xffffffff00000000) | u64::from(j + 1);
    }
    fn visit(&self, x: Word, mut f: impl FnMut(u32) -> Option<u64>) -> Option<u64> {
        let h = Self::hash(x);
        let mask = self.slots.len() - 1;
        let mut pos = h as usize & mask;
        loop {
            let slot = self.slots[pos];
            if slot == 0 {
                return None;
            }
            if (slot ^ h) >> 32 == 0 {
                if let Some(p) = f((slot as u32) - 1) {
                    return Some(p);
                }
            }
            pos = (pos + 1) & mask;
        }
    }
}

fn stride(period: u32, period_count: u32, giant_count: u32, window: u32, q: u32) -> u32 {
    let target = (f64::from(window) * f64::from(giant_count)
        / (f64::from(period) * f64::from(period_count) * f64::from(q)))
    .sqrt();
    let mut lower = (target.floor() as u32).max(1);
    while lower > 1 && gcd(lower, q) != 1 {
        lower -= 1;
    }
    let mut upper = (target.ceil() as u32).max(1);
    while gcd(upper, q) != 1 {
        upper += 1;
    }
    // Minimize C*k+G/k using integers for the final neighboring choices.
    let left = u64::from(period_count)
        * u64::from(q)
        * u64::from(period)
        * u64::from(lower)
        * u64::from(upper);
    let right = u64::from(giant_count) * u64::from(window);
    if left >= right {
        lower * period
    } else {
        upper * period
    }
}

#[derive(Default)]
struct Counts {
    babies: u32,
    giants: u32,
    tags: u32,
    stride: u32,
}

// Periodic gaps use one Montgomery multiplication per jump in the two-sided variant.
fn make_jumps(m: Mod, cycle: &[u32], period: u32, exponent: i128) -> Vec<Word> {
    let mut gaps: Vec<_> = cycle.windows(2).map(|p| p[1] - p[0]).collect();
    gaps.push(period + cycle[0] - cycle[cycle.len() - 1]);
    let mut unique = gaps.clone();
    unique.sort_unstable();
    unique.dedup();
    let mut binary = vec![m.power_two(exponent)];
    let max = *unique.last().unwrap();
    while (1u64 << binary.len()) <= u64::from(max) {
        let last = *binary.last().unwrap();
        binary.push(m.mul(last, last));
    }
    let values: Vec<_> = unique
        .iter()
        .map(|&g| {
            let mut bits = g;
            let mut value = binary[bits.trailing_zeros() as usize];
            bits &= bits - 1;
            while bits != 0 {
                value = m.mul(value, binary[bits.trailing_zeros() as usize]);
                bits &= bits - 1;
            }
            value
        })
        .collect();
    gaps.into_iter()
        .map(|g| values[unique.binary_search(&g).unwrap()])
        .collect()
}

#[derive(Clone, Copy)]
struct Layout {
    extra: u32,
    q: u32,
    m: u32,
}

fn choose(n: Word, window: u32, variant: u32) -> Layout {
    // (extra,q) assigns each of 7 and 11 to the baby wheel, giant wheel, or neither.
    let choices: &[(u32, u32)] = match variant {
        0 => &[(1, 1)],
        1 => &[(1, Q)],
        2 => &[(Q, 1)],
        3 => &[(1, 1), (7, 1), (11, 1), (Q, 1)],
        4 => &[
            (1, 1),
            (7, 1),
            (11, 1),
            (Q, 1),
            (1, 7),
            (1, 11),
            (1, Q),
            (7, 11),
            (11, 7),
        ],
        _ => unreachable!(),
    };
    let base = wheel(W).residues(n).len() as u32;
    choices
        .iter()
        .map(|&(extra, q)| {
            let period = W * extra;
            let baby_count = base * wheel(extra).residues(n).len() as u32;
            let giant_count = wheel(q).residues(n).len() as u32;
            let m = stride(period, baby_count, giant_count, window, q);
            let estimated = f64::from(baby_count * (m / period))
                + f64::from(giant_count) * (f64::from(window) / f64::from(m) + f64::from(q - 1))
                    / f64::from(q);
            (Layout { extra, q, m }, estimated)
        })
        .min_by(|a, b| a.1.total_cmp(&b.1))
        .unwrap()
        .0
}

fn baby_offsets(n: Word, origin: u64, layout: Layout) -> Vec<u32> {
    let small = wheel(W).offsets(n, origin, layout.q);
    let extra = layout.extra;
    if extra == 1 {
        return small;
    }
    let aux = wheel(extra).offsets(n, origin, layout.q);
    let mut allowed = vec![false; 2 * extra as usize];
    for &r in &aux {
        allowed[r as usize] = true;
        allowed[(r + extra) as usize] = true;
    }
    let residues: Vec<_> = small.iter().map(|j| (j % extra) as usize).collect();
    let mut combined = Vec::with_capacity(small.len() * aux.len());
    for k in 0..extra {
        let shift = (k * W % extra) as usize;
        for (&j, &reduced) in small.iter().zip(&residues) {
            if allowed[shift + reduced] {
                combined.push(k * W + j);
            }
        }
    }
    combined
}

fn search(n: Word, window: u32, variant: u32, counts: &mut Counts) -> Option<u64> {
    if n <= 1 || n >> 104 != 0 || n & 1 == 0 || window == 0 || window > 1 << 28 || variant > 4 {
        return None;
    }
    let origin = 1 + sqrt_floor(4 * n - 1);
    let layout = choose(n, window, variant);
    let Layout { extra, q, m } = layout;
    let period_len = W * extra;
    let babies = baby_offsets(n, origin, layout);
    let giant_offsets = wheel(q).offsets(n, origin, m % q);
    counts.stride = m;
    let md = Mod::new(n);
    let nperiods = m / period_len;
    let mut table = Table::new(babies.len() * nperiods as usize);
    let jmax = (nperiods - 1) * period_len + babies[babies.len() - 1];
    let jmin = babies[0];
    let mut baby = md.power_two(-i128::from(jmin) * i128::from(q));
    let jumps = if q != 1 {
        make_jumps(md, &babies, period_len, -i128::from(q))
    } else {
        Vec::new()
    };
    for base in (0..m).step_by(period_len as usize) {
        for (k, &off) in babies.iter().enumerate() {
            let j = base + off;
            if q == 1 && j >= window {
                break;
            }
            table.insert(baby, j);
            counts.babies += 1;
            if q == 1 {
                let next = babies.get(k + 1).copied().unwrap_or(period_len + babies[0]);
                baby = md.divide(baby, next - off);
            } else {
                baby = md.mul(baby, jumps[k]);
            }
        }
    }
    let lo = -(i64::from(jmax) * i64::from(q) / i64::from(m)); // ceil(-jmax*Q/M)
    let hi = (i64::from(window) - 1 - i64::from(jmin) * i64::from(q)).div_euclid(i64::from(m));
    if hi < lo {
        return None;
    }
    let q64 = i64::from(q);
    let phase = lo.rem_euclid(q64) as u32;
    let mut period = lo - i64::from(phase);
    let mut k = giant_offsets.partition_point(|&g| g < phase);
    if k == giant_offsets.len() {
        k = 0;
        period += q64;
    }
    let mut i = period + i64::from(giant_offsets[k]);
    if i > hi {
        return None;
    }
    let exponent = i128::from(i) * i128::from(m) - (n as i128 + 1 - i128::from(origin));
    let mut giant = md.power_two(exponent);
    let jumps = make_jumps(md, &giant_offsets, q, i128::from(m));
    while i <= hi {
        counts.giants += 1;
        if let Some(f) = table.visit(giant, |j| {
            counts.tags += 1;
            let z = i * i64::from(m) + i64::from(j) * q64;
            if !(0..i64::from(window)).contains(&z) {
                return None;
            }
            verify(n, origin + z as u64)
        }) {
            return Some(f);
        }
        giant = md.mul(giant, jumps[k]);
        k += 1;
        if k == giant_offsets.len() {
            k = 0;
            period += q64;
        }
        i = period + i64::from(giant_offsets[k]);
    }
    None
}

/// Uses two unsigned words for a small synthetic integer; the caller owns the output word.
#[no_mangle]
pub unsafe extern "C" fn split_factor(
    hi: u64,
    lo: u64,
    window_bits: u32,
    variant: u32,
    out: *mut u64,
) -> i32 {
    if out.is_null() || window_bits > 28 {
        return 0;
    }
    let n = (Word::from(hi) << 64) | Word::from(lo);
    if let Some(p) = search(n, 1u32 << window_bits, variant, &mut Counts::default()) {
        unsafe { *out = p };
        1
    } else {
        0
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn all_small_orders_and_endpoints() {
        let ps = [
            3u64, 5, 7, 11, 13, 17, 19, 23, 31, 37, 43, 47, 53, 59, 61, 67, 71, 73, 79, 97, 101,
        ];
        for (i, &p) in ps.iter().enumerate() {
            for &s in &ps[i + 1..] {
                let n = Word::from(p * s);
                let z = p + s - 1 - sqrt_floor(4 * n - 1);
                for l in [0, z, z + 1, 128] {
                    for variant in 0..=4 {
                        assert_eq!(
                            search(n, l as u32, variant, &mut Counts::default()),
                            (z < l).then_some(p),
                            "n={n} l={l} variant={variant}"
                        );
                    }
                }
            }
        }
    }
    #[test]
    fn montgomery_and_jumps() {
        let n = (1u128 << 103) + 191;
        let m = Mod::new(n);
        for i in 0..110 {
            for j in [-81i128, -11, 0, 1, 17, 301] {
                assert_eq!(m.mul(m.power_two(i), m.power_two(j)), m.power_two(i + j));
            }
        }
    }
}
