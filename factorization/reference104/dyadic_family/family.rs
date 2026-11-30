//! Scalar MPQS with either dyadic, odd-anchored dyadic, or prime-square coefficients.
use std::collections::{HashMap, HashSet};
use std::ffi::{c_char, CStr};
use std::io::{self, BufRead};
use std::sync::OnceLock;

const MAX_POLYS: usize = 64;
const WORDS: usize = 8;
const PS: usize = 8192;
type Bits = [u64; WORDS];

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn add_mod(a: u128, b: u128, n: u128) -> u128 {
    if a >= n - b {
        a - (n - b)
    } else {
        a + b
    }
}
fn product(mut a: u128, mut b: u128, n: u128) -> u128 {
    if let Some(v) = a.checked_mul(b) {
        return v % n;
    }
    let mut r = 0;
    while b != 0 {
        if b & 1 != 0 {
            r = add_mod(r, a, n);
        }
        b >>= 1;
        a = add_mod(a, a, n);
    }
    r
}
fn power(mut a: u64, mut e: u64, p: u64) -> u64 {
    let mut r = 1;
    while e != 0 {
        if e & 1 != 0 {
            r = r * a % p;
        }
        a = a * a % p;
        e >>= 1;
    }
    r
}
fn root(z: u64, p: u64) -> Option<u64> {
    if z == 0 {
        return Some(0);
    }
    if p % 4 == 3 {
        let r = power(z, (p + 1) / 4, p);
        return (r * r % p == z).then_some(r);
    }
    if power(z, (p - 1) / 2, p) != 1 {
        return None;
    }
    let mut s = (p - 1).trailing_zeros();
    let q = (p - 1) >> s;
    let mut t = power(z, q, p);
    let mut r = power(z, q.div_ceil(2), p);
    if t == 1 {
        return Some(r);
    }
    let w = (2..p).find(|&v| power(v, (p - 1) / 2, p) != 1).unwrap();
    let mut c = power(w, q, p);
    while t != 1 {
        let mut i = 0;
        let mut v = t;
        while v != 1 {
            i += 1;
            v = v * v % p;
        }
        let h = power(c, 1 << (s - i - 1), p);
        r = r * h % p;
        c = h * h % p;
        t = t * c % p;
        s = i;
    }
    Some(r)
}
fn inv(mut a: u64, mut p: u64) -> u64 {
    let modulus = p;
    let (mut x, mut y) = (1i64, 0i64);
    while p != 0 {
        let q = a / p;
        (a, p) = (p, a % p);
        (x, y) = (y, x - q as i64 * y);
    }
    assert_eq!(a, 1);
    x.rem_euclid(modulus as i64) as u64
}
fn prime(x: u64) -> bool {
    x >= 2 && (2..=x.isqrt()).all(|p| x % p != 0)
}
fn primes() -> &'static [u64] {
    static PRIMES: OnceLock<Vec<u64>> = OnceLock::new();
    PRIMES.get_or_init(|| (3..=PS as u64).step_by(2).filter(|&x| prime(x)).collect())
}

#[derive(Clone, Copy)]
struct Base {
    p: u64,
    r: u64,
    weight: u16,
    inverse128: u128,
    limit: u128,
}
impl Base {
    fn new(p: u64, r: u64) -> Self {
        let mut m = 1u128;
        let k = u128::from(p);
        for _ in 0..7 {
            m = m.wrapping_mul(2u128.wrapping_sub(k.wrapping_mul(m)));
        }
        Self {
            p,
            r,
            weight: ((p as f64).log2() * 4.0).round() as u16,
            inverse128: m,
            limit: u128::MAX / k,
        }
    }
    fn divide(self, v: u128) -> Option<u128> {
        let q = v.wrapping_mul(self.inverse128);
        (q <= self.limit).then_some(q)
    }
}
#[derive(Clone, Copy, PartialEq, Eq)]
enum Family {
    Dyadic,
    Anchored,
    PrimeSquare,
}
fn family(s: &str) -> Option<Family> {
    match s {
        "cross1" => Some(Family::Dyadic),
        "cross4" => Some(Family::Anchored),
        "cross12" => Some(Family::PrimeSquare),
        _ => None,
    }
}
#[derive(Clone)]
struct Job {
    a: u64,
    b: u64,
    c: i128,
    scale: u64,
    odd: Vec<usize>,
}
fn coefficient(n: u128, k: u64, a: u64, b: u64) -> i128 {
    let divisor = u128::from(a) * 4;
    let den = divisor as i128;
    let extra = (u128::from(k) * (n % divisor)) as i128 - i128::from(b) * i128::from(b);
    assert_eq!(extra % den, 0);
    -((n / divisor * k as u128) as i128 + extra / den)
}
// Return exactly one representative modulo 2^(e+1), up to negation,
// with r^2 = D modulo 2^(e+2). All arithmetic below uses the low 64 bits.
fn dyadic_root(d: u64, e: u32) -> u64 {
    assert!(d % 8 == 1 && e <= 60);
    let mut r = 1u64;
    for bit in 3..e + 2 {
        if ((r.wrapping_mul(r) ^ d) >> bit) & 1 != 0 {
            r += 1 << (bit - 1);
        }
    }
    r % (1u64 << (e + 1))
}
fn folded(b: u64, a: u64) -> u64 {
    let r = b % (2 * a);
    r.min(2 * a - r)
}
fn make_anchor(n: u128, k: u64, e: u32, anchors: &[usize], fb: &[Base]) -> Vec<Job> {
    let mut a = 1u64 << e;
    let mut residues = vec![dyadic_root((n as u64).wrapping_mul(k), e)];
    for &index in anchors {
        let p = fb[index].p;
        let r = fb[index].r;
        let period = 2 * a;
        let inverse = inv(period % p, p);
        residues = residues
            .iter()
            .flat_map(|&b| [r, p - r].map(|v| b + period * ((v + p - b % p) % p * inverse % p)))
            .collect();
        a *= p;
    }
    let mut odd = Vec::new();
    if e % 2 != 0 {
        odd.push(1);
    }
    odd.extend(anchors.iter().map(|i| i + 2));
    residues.iter_mut().for_each(|b| *b = folded(*b, a));
    residues.sort_unstable();
    residues.dedup();
    residues
        .into_iter()
        .map(|b| Job {
            a,
            b,
            c: coefficient(n, k, a, b),
            scale: 2u64 << (e / 2),
            odd: odd.clone(),
        })
        .collect()
}
fn mismatch(target: f64, a: f64) -> f64 {
    let r = a / target;
    (1.0 / r).max(2.0 * r - 1.0 / r)
}
fn exponent(target: f64, m: u64) -> u32 {
    let e = (target / m as f64).log2().floor().clamp(3.0, 59.0) as u32;
    if mismatch(target, ((1u64 << (e + 1)) * m) as f64) < mismatch(target, ((1u64 << e) * m) as f64)
    {
        e + 1
    } else {
        e
    }
}
struct Jobs<'a> {
    n: u128,
    k: u64,
    fb: &'a [Base],
    kind: Family,
    cursor: u64,
    packets: Vec<(u32, Vec<usize>)>,
    next: usize,
    pending: std::vec::IntoIter<Job>,
}
impl<'a> Jobs<'a> {
    fn new(n: u128, k: u64, half: usize, fb: &'a [Base], kind: Family) -> Self {
        let target = ((n as f64) * (k as f64) / 2.).sqrt() / half as f64;
        let mut packets = Vec::new();
        if kind == Family::Dyadic {
            let e = exponent(target, 1);
            let mut levels: Vec<u32> = ((e.saturating_sub(4)).max(3)..=(e + 4).min(60)).collect();
            levels.sort_by(|&l, &r| {
                mismatch(target, (1u64 << l) as f64)
                    .total_cmp(&mismatch(target, (1u64 << r) as f64))
            });
            packets.extend(levels.into_iter().map(|level| (level, vec![])));
        } else if kind == Family::Anchored {
            let selected: Vec<usize> = fb
                .iter()
                .enumerate()
                .filter(|(_, x)| x.r != 0)
                .take(12)
                .map(|(i, _)| i)
                .collect();
            let mut sets = vec![vec![]];
            for (i, &u) in selected.iter().enumerate() {
                sets.push(vec![u]);
                for &v in &selected[..i] {
                    sets.push(vec![v, u]);
                }
            }
            let mut ranked = Vec::new();
            for ids in sets {
                let m = ids.iter().map(|&i| fb[i].p).product();
                let e = exponent(target, m);
                ranked.push((mismatch(target, ((1u64 << e) * m) as f64), e, ids));
            }
            ranked.sort_by(|x, y| x.0.total_cmp(&y.0).then_with(|| x.2.cmp(&y.2)));
            packets.extend(ranked.into_iter().map(|(_, e, ids)| (e, ids)));
        }
        Self {
            n,
            k,
            kind,
            fb,
            packets,
            next: 0,
            pending: vec![].into_iter(),
            cursor: (target.sqrt() as u64).max(3) | 1,
        }
    }
    fn next(&mut self) -> Option<Job> {
        if self.kind == Family::PrimeSquare {
            loop {
                let q = self.cursor;
                self.cursor += 2;
                if !prime(q) {
                    continue;
                }
                let z = (self.n % u128::from(q)) as u64 * (self.k % q) % q;
                let Some(r) = root(z, q) else {
                    continue;
                };
                if r == 0 {
                    continue;
                }
                let a = q * q;
                let square = (self.n % u128::from(a)) * u128::from(self.k) % u128::from(a);
                let delta = (square as i128 - i128::from(r) * i128::from(r)) / i128::from(q);
                let digit = (delta.rem_euclid(q as i128) as u64) * inv(2 * r % q, q) % q;
                let b = r + q * digit;
                let b = if b % 2 == 0 { a - b } else { b };
                return Some(Job {
                    a,
                    b,
                    c: coefficient(self.n, self.k, a, b),
                    scale: 2 * q,
                    odd: vec![],
                });
            }
        }
        loop {
            if let Some(job) = self.pending.next() {
                return Some(job);
            }
            let (e, ids) = self.packets.get(self.next)?;
            self.pending = make_anchor(self.n, self.k, *e, ids, self.fb).into_iter();
            self.next += 1;
        }
    }
}

fn mark(scores: &mut [u16], half: usize, r: u64, p: u64, weight: u16) {
    let start = (r + half as u64 % p) % p;
    for i in (start as usize..scores.len()).step_by(p as usize) {
        scores[i] += weight;
    }
}
fn paint(
    scores: &mut [u16],
    half: usize,
    job: &Job,
    fb: &[Base],
    inverses: &mut Vec<u64>,
    old: &mut u64,
) {
    if *old != job.a {
        inverses.clear();
        inverses.extend(fb.iter().map(|b| {
            let m = (2 * (job.a % b.p)) % b.p;
            if m == 0 {
                0
            } else {
                inv(m, b.p)
            }
        }));
        *old = job.a;
    }
    scores.fill(0);
    for (&prime, &inverse) in fb.iter().zip(inverses.iter()) {
        let Base { p, r, weight, .. } = prime;
        let b = job.b % p;
        let (first, second) = if inverse != 0 {
            (
                ((p + r - b) % p) * inverse % p,
                ((2 * p - r - b) % p) * inverse % p,
            )
        } else {
            assert_ne!(b, 0);
            let t = (-job.c).rem_euclid(i128::from(p)) as u64 * inv(b, p) % p;
            (t, t)
        };
        for &x0 in &[first, second][..if first == second { 1 } else { 2 }] {
            mark(scores, half, x0, p, weight);
            if p > 31 {
                continue;
            }
            let derivative = (2 * (job.a % p) * x0 + b) % p;
            if derivative == 0 {
                continue;
            }
            let inverse = inv(derivative, p);
            let mut step = p;
            let mut x = i128::from(x0);
            while step * p <= 2048 {
                let f = (i128::from(job.a) * x + i128::from(job.b)) * x + job.c;
                let digit =
                    (-(f / i128::from(step))).rem_euclid(i128::from(p)) as u64 * inverse % p;
                x += i128::from(step * digit);
                step *= p;
                mark(scores, half, x as u64, step, weight);
            }
        }
    }
}

#[derive(Default)]
struct Counts {
    polynomials: u64,
    positions: u64,
    scored: u64,
    eligible: u64,
    duplicates: u64,
    full: u64,
    paired: u64,
    dependencies: u64,
}
#[derive(Clone)]
struct Primitive {
    u: u128,
    scale: u64,
    indices: Vec<usize>,
}
struct Row {
    parts: Vec<Primitive>,
    extra: u64,
}
fn toggle(mask: &mut Bits, id: usize) {
    mask[id / 64] ^= 1u64 << (id % 64);
}
fn xor(a: &mut Bits, b: &Bits) {
    for (x, &y) in a.iter_mut().zip(b) {
        *x ^= y;
    }
}
fn pivot(bits: &Bits) -> Option<usize> {
    bits.iter()
        .enumerate()
        .rev()
        .find(|(_, w)| **w != 0)
        .map(|(i, w)| 64 * i + (63 - w.leading_zeros() as usize))
}
fn extracted(n: u128, fb: &[Base], chosen: &[&Row]) -> Option<u128> {
    let mut x = 1;
    let mut y = 1;
    let mut powers = vec![0u32; fb.len() + 2];
    for &row in chosen {
        y = product(y, u128::from(row.extra), n);
        for part in &row.parts {
            x = product(x, part.u % n, n);
            y = product(y, u128::from(part.scale), n);
            for &id in &part.indices {
                powers[id] += 1;
            }
        }
    }
    for (idx, e) in powers.into_iter().enumerate() {
        assert_eq!(e % 2, 0);
        if idx == 0 {
            continue;
        }
        let p = if idx == 1 { 2 } else { fb[idx - 2].p };
        for _ in 0..e / 2 {
            y = product(y, u128::from(p), n);
        }
    }
    assert_eq!(product(x, x, n), product(y, y, n));
    let g = gcd(x.abs_diff(y), n);
    (g > 1 && g < n).then_some(g)
}
struct Collector {
    seen: HashSet<u128>,
    partial: HashMap<u64, Primitive>,
    saved: Vec<Row>,
    pivots: Vec<Option<(Bits, Bits)>>,
}
impl Collector {
    fn new(primes: usize) -> Self {
        Self {
            seen: HashSet::new(),
            partial: HashMap::new(),
            saved: Vec::new(),
            pivots: vec![None; primes + 2],
        }
    }
    fn add(
        &mut self,
        n: u128,
        fb: &[Base],
        part: Primitive,
        rem: u64,
        c: &mut Counts,
    ) -> Option<u128> {
        if !self.seen.insert(part.u) {
            c.duplicates += 1;
            return None;
        }
        let s = rem.isqrt();
        let row = if s * s == rem {
            c.full += 1;
            Row {
                parts: vec![part],
                extra: s,
            }
        } else if let Some(prev) = self.partial.remove(&rem) {
            c.paired += 1;
            Row {
                parts: vec![prev, part],
                extra: rem,
            }
        } else {
            self.partial.insert(rem, part);
            return None;
        };
        let mut mask = [0u64; WORDS];
        let mut history = [0u64; WORDS];
        for r in &row.parts {
            for &j in &r.indices {
                toggle(&mut mask, j);
            }
        }
        while let Some(j) = pivot(&mask) {
            if let Some((bits, src)) = &self.pivots[j] {
                xor(&mut mask, bits);
                xor(&mut history, src);
            } else {
                toggle(&mut history, self.saved.len());
                self.pivots[j] = Some((mask, history));
                self.saved.push(row);
                return None;
            }
        }
        c.dependencies += 1;
        let mut chosen = vec![&row];
        for (i, &w) in history.iter().enumerate() {
            let mut word = w;
            while word != 0 {
                let j = i * 64 + word.trailing_zeros() as usize;
                chosen.push(&self.saved[j]);
                word &= word - 1;
            }
        }
        extracted(n, fb, &chosen)
    }
}
fn search(n: u128, kind: Family, cap: usize, c: &mut Counts) -> Option<u128> {
    let bits = n.ilog2() + 1;
    let k = (n % 8) as u64; // kN = 1 mod 8.
    let (half, size) = match bits {
        0..=80 => (1024, 64),
        81..=96 => (3072, 132),
        97..=104 => (4096, 190),
        105..=120 => (8192, 340),
        _ => (12288, 400),
    };
    let mut fb = Vec::with_capacity(size);
    let g = gcd(n, u128::from(k));
    if g > 1 {
        return Some(g);
    }
    for &p in primes() {
        let z = (n % u128::from(p)) as u64 * (k % p) % p;
        if z == 0 && n % u128::from(p) == 0 {
            return Some(u128::from(p));
        }
        if let Some(r) = root(z, p) {
            fb.push(Base::new(p, r));
        }
        if fb.len() == size {
            break;
        }
    }
    let mut jobs = Jobs::new(n, k, half, &fb, kind);
    let mut collector = Collector::new(fb.len());
    let maxp = fb.last().unwrap().p;
    let large = maxp * maxp;
    let allowance = 4 * (large.ilog2() + 1) as u16 + 8;
    let mut scores = vec![0u16; 2 * half];
    let mut inverses = Vec::new();
    let mut old = 0;
    for _ in 0..cap {
        let Some(job) = jobs.next() else {
            break;
        };
        paint(&mut scores, half, &job, &fb, &mut inverses, &mut old);
        c.polynomials += 1;
        c.positions += scores.len() as u64;
        let a = i128::from(job.a);
        let b = i128::from(job.b);
        let x0 = -(half as i128);
        let mut f = (a * x0 + b) * x0 + job.c;
        let mut delta = a * (2 * x0 + 1) + b;
        for (idx, &score) in scores.iter().enumerate() {
            let value = f;
            f += delta;
            delta += 2 * a;
            if value == 0 {
                continue;
            }
            let abs = value.unsigned_abs();
            let twos = abs.trailing_zeros();
            let mut rest = abs >> twos;
            if 4 * (rest.ilog2() as u16) > score + allowance {
                continue;
            }
            c.scored += 1;
            let mut indices = job.odd.clone();
            if value < 0 {
                indices.push(0);
            }
            for _ in 0..twos {
                indices.push(1);
            }
            for (i, &p) in fb.iter().enumerate() {
                if rest == 1 {
                    break;
                }
                while let Some(q) = p.divide(rest) {
                    rest = q;
                    indices.push(i + 2);
                }
            }
            if rest > u128::from(large) {
                continue;
            }
            let x = idx as i128 - half as i128;
            let u = (2 * a * x + b).unsigned_abs();
            c.eligible += 1;
            if let Some(g) = collector.add(
                n,
                &fb,
                Primitive {
                    u,
                    scale: job.scale,
                    indices,
                },
                rest as u64,
                c,
            ) {
                return Some(g);
            }
        }
    }
    None
}
fn input(s: &str) -> Option<u128> {
    if s.is_empty() || s.len() > 32 || !s.bytes().all(|b| b.is_ascii_hexdigit()) {
        return None;
    }
    let n = u128::from_str_radix(s, 16).ok()?;
    (n >= 1u128 << 71 && n % 2 == 1).then_some(n)
}
#[no_mangle]
pub unsafe extern "C" fn cross_probe(
    stage: *const c_char,
    text: *const c_char,
    out: *mut c_char,
) -> i32 {
    if out.is_null() {
        return -1;
    }
    unsafe {
        *out = 0;
    }
    if stage.is_null() || text.is_null() {
        return -1;
    }
    let Some(kind) = unsafe { CStr::from_ptr(stage) }
        .to_str()
        .ok()
        .and_then(family)
    else {
        return -1;
    };
    let Some(n) = unsafe { CStr::from_ptr(text) }
        .to_str()
        .ok()
        .and_then(input)
    else {
        return -1;
    };
    let Some(g) = search(n, kind, MAX_POLYS, &mut Counts::default()) else {
        return 0;
    };
    if g <= 1 || g >= n || n % g != 0 {
        return -1;
    }
    let hex = format!("{g:x}");
    unsafe {
        std::ptr::copy_nonoverlapping(hex.as_ptr(), out.cast(), hex.len());
        *out.add(hex.len()) = 0;
    }
    1
}
#[allow(dead_code)]
fn main() {
    let args: Vec<String> = std::env::args().collect();
    let kind = family(args.get(1).expect("cross1, cross4 or cross12")).expect("unknown family");
    let cap = args
        .get(2)
        .map(|s| s.parse().expect("polynomial budget"))
        .unwrap_or(MAX_POLYS);
    for line in io::stdin().lock().lines() {
        let s = line.unwrap();
        let n = input(s.trim()).expect("odd 72 to 128 bit integer in hex");
        let mut c = Counts::default();
        let f = search(n, kind, cap, &mut c);
        println!(
            "{n:x} {:x} {} {} {} {} {} {} {} {}",
            f.unwrap_or(0),
            c.polynomials,
            c.positions,
            c.scored,
            c.eligible,
            c.duplicates,
            c.full,
            c.paired,
            c.dependencies
        );
    }
}
