use std::collections::BTreeSet;
use std::fmt::Write as _;
use std::fs;
use std::hint::black_box;
use std::time::Instant;

#[path = "../quotient.rs"]
#[allow(dead_code)]
mod original;

const CAP: usize = 262_144;
const MOD_LIMIT: u64 = 1 << 63;
const ARMS: [&str; 4] = ["klein", "rho", "flint", "edwards"];
type Point = (u64, u64);

#[repr(C)]
#[derive(Default)]
struct WordFactors {
    count: i32,
    exponents: [i32; 15],
    primes: [u64; 15],
}

#[link(name = "flint")]
unsafe extern "C" {
    fn n_factor(out: *mut WordFactors, n: u64, proved: i32);
}
#[link(name = "a4pair")]
unsafe extern "C" {
    fn a4pair_verdict(hi: u64, lo: u64) -> i32;
}
unsafe extern "C" {
    fn getfactor_uecm_edw(n: u64, arbitrary: i32, state: *mut u64) -> u64;
}

fn random(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e3779b97f4a7c15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}

fn prime(n: u64) -> bool {
    n >= 2 && (2..=n.isqrt()).all(|d| !n.is_multiple_of(d))
}

fn draw_prime(bits: u32, state: &mut u64) -> u64 {
    loop {
        let p = (random(state) & ((1 << bits) - 1)) | (1 << (bits - 1)) | 1;
        if prime(p) {
            return p;
        }
    }
}

fn panel(input: &str, labels: &str) {
    let mut ns = String::from("bits\tn\n");
    let mut expected = String::from("bits\tn\tp\tq\n");
    let mut state = 0x2f8b2e70a64dc913;
    let mut seen = BTreeSet::new();
    for bits in [48, 56, 60] {
        let mut accepted = 0;
        while accepted < 48 {
            let a = draw_prime(bits / 2, &mut state);
            let b = draw_prime(bits / 2, &mut state);
            let n = a * b;
            if a != b && n.ilog2() + 1 == bits && seen.insert(n) {
                writeln!(ns, "{bits}\t{n}").unwrap();
                writeln!(expected, "{bits}\t{n}\t{}\t{}", a.min(b), a.max(b)).unwrap();
                accepted += 1;
            }
        }
    }
    fs::write(input, ns).unwrap();
    fs::write(labels, expected).unwrap();
}

#[derive(Clone, Copy)]
struct Montgomery {
    n: u64,
    inv: u64,
    one: u64,
    r2: u64,
}

impl Montgomery {
    fn new(n: u64) -> Self {
        assert!(n > 3 && n < MOD_LIMIT && n % 2 == 1);
        let mut inv = 1u64;
        for _ in 0..6 {
            inv = inv.wrapping_mul(2u64.wrapping_sub(n.wrapping_mul(inv)));
        }
        let one = ((1u128 << 64) % u128::from(n)) as u64;
        let r2 = ref_mul(one, one, n);
        Self {
            n,
            inv: inv.wrapping_neg(),
            one,
            r2,
        }
    }
    // Both residues are < n. As n < 2^63, t + (t_low*n')_low*n < 2^128.
    #[inline(always)]
    fn mul(self, a: u64, b: u64) -> u64 {
        let t = u128::from(a) * u128::from(b);
        let m = (t as u64).wrapping_mul(self.inv);
        let u = ((t + u128::from(m) * u128::from(self.n)) >> 64) as u64;
        if u >= self.n {
            u - self.n
        } else {
            u
        }
    }
    #[inline(always)]
    fn add(self, a: u64, b: u64) -> u64 {
        let v = a + b;
        if v >= self.n {
            v - self.n
        } else {
            v
        }
    }
    #[inline(always)]
    fn sub(self, a: u64, b: u64) -> u64 {
        if a >= b {
            a - b
        } else {
            self.n - (b - a)
        }
    }
    fn encode(self, x: u64) -> u64 {
        self.mul(x % self.n, self.r2)
    }
    #[inline(always)]
    fn fourth(self, x: u64) -> u64 {
        let sq = self.mul(x, x);
        self.mul(sq, sq)
    }
    #[inline(always)]
    fn klein(self, (x, y): Point) -> Point {
        let (x4, y4) = (self.fourth(x), self.fourth(y));
        let ab = self.mul(x4, y4);
        let d = self.sub(x4, y4);
        let v = self.mul(d, d);
        let twice = self.add(ab, ab);
        let four = self.add(twice, twice);
        let eight = self.add(four, four);
        let u = self.add(v, self.add(eight, eight));
        let a = self.mul(self.mul(u, u), u);
        let b = self.mul(ab, self.mul(v, v));
        let z = self.add(a, self.add(self.add(b, b), b));
        (z, self.add(z, b))
    }
}

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn walk<T: Copy>(
    m: Montgomery,
    seed: T,
    mut step: impl FnMut(T) -> T,
    mut difference: impl FnMut(T, T) -> u64,
) -> (Option<u64>, usize) {
    let mut moving = seed;
    let mut calls = 0;
    let mut span = 1;
    while calls < CAP {
        let anchor = moving;
        let remaining = span.min(CAP - calls);
        for offset in (0..remaining).step_by(8) {
            let count = (remaining - offset).min(8);
            let mut diffs = [0; 8];
            let mut product = m.one;
            for d in &mut diffs[..count] {
                moving = step(moving);
                calls += 1;
                *d = difference(anchor, moving);
                product = m.mul(product, *d);
            }
            let g = gcd(product, m.n);
            if g == m.n {
                for &d in &diffs[..count] {
                    let h = gcd(m.n, d);
                    if h > 1 && h < m.n {
                        return (Some(h), calls);
                    }
                }
                assert!(diffs[..count].contains(&0));
                return (None, calls);
            }
            if g > 1 {
                return (Some(g), calls);
            }
        }
        span *= 2;
    }
    (None, calls)
}

fn orbit(n: u64, arm: usize) -> (Option<u64>, usize) {
    let m = Montgomery::new(n);
    let two = m.add(m.one, m.one);
    if arm == 0 {
        walk(
            m,
            (two, m.one),
            |v| m.klein(v),
            |(x, y), (w, z)| m.sub(m.mul(x, z), m.mul(y, w)),
        )
    } else {
        let three = m.add(two, m.one);
        walk(m, two, |x| m.add(m.mul(x, x), three), |x, y| m.sub(x, y))
    }
}

fn ref_mul(a: u64, b: u64, n: u64) -> u64 {
    ((a as u128) * (b as u128) % (n as u128)) as u64
}
fn ref_klein((x, y): Point, n: u64) -> Point {
    let m = |a, b| ref_mul(a, b, n);
    let add = |a: u64, b: u64| ((u128::from(a) + u128::from(b)) % u128::from(n)) as u64;
    let fourth = |a| m(m(a, a), m(a, a));
    let (x4, y4) = (fourth(x), fourth(y));
    let ab = m(x4, y4);
    let dif = add(x4, n - y4);
    let v = m(dif, dif);
    let u = add(v, m(ab, 16));
    let a = m(u, m(u, u));
    let b = m(ab, m(v, v));
    (add(a, m(3, b)), add(a, m(4, b)))
}

fn check() {
    let mut state = 0x1fd71d8c73f146b9;
    let mut pairs = 0;
    for n in [
        5,
        15,
        77,
        1081,
        (1 << 32) - 1,
        (1 << 48) + 1,
        (1 << 60) - 1,
        MOD_LIMIT - 1,
        MOD_LIMIT - 25,
    ] {
        let m = Montgomery::new(n);
        let mut vals = vec![0, 1, 2, n / 2, n - 2, n - 1];
        vals.extend((0..32).map(|_| random(&mut state) % n));
        for &a in &vals {
            for &b in &vals {
                let (x, y) = (m.encode(a), m.encode(b));
                assert_eq!(m.mul(m.mul(x, y), 1), ref_mul(a, b, n));
                assert_eq!(m.mul(m.add(x, y), 1), (a + b) % n);
                assert_eq!(m.mul(m.sub(x, y), 1), (a + n - b) % n);
                let (w, z) = m.klein((x, y));
                assert_eq!((m.mul(w, 1), m.mul(z, 1)), ref_klein((a, b), n));
                pairs += 1;
            }
        }
    }
    let mut walks = 0;
    for p in [7, 11, 13, 17, 19, 23, 29, 31] {
        for q in [37, 41, 43, 47, 53, 59, 61] {
            let n = p * q;
            for (arm, old) in [original::try_klein(n), original::try_rho(n)]
                .into_iter()
                .enumerate()
            {
                assert!(old.1 < 384);
                assert_eq!(orbit(n, arm), old);
                walks += 1;
            }
        }
    }
    println!(
        "{pairs} Montgomery operand pairs and quotient steps, {walks} complete walks verified"
    );
}

fn flint(n: u64) -> [u64; 2] {
    let mut f = WordFactors::default();
    unsafe { n_factor(&mut f, n, 1) };
    assert_eq!((f.count, f.exponents[0], f.exponents[1]), (2, 1, 1));
    let (a, b) = (f.primes[0], f.primes[1]);
    [a.min(b), a.max(b)]
}

fn extract(n: u64, arm: usize) -> ([u64; 2], usize, &'static str) {
    if arm == 2 {
        return (flint(n), 0, "flint");
    }
    let (d, steps) = if arm == 3 {
        let mut key = n;
        let mut state = random(&mut key);
        let d = unsafe { getfactor_uecm_edw(n, 1, &mut state) };
        ((d > 1 && d < n).then_some(d), 0)
    } else {
        orbit(n, arm)
    };
    if let Some(d) = d {
        assert_eq!(n % d, 0);
        let e = n / d;
        ([d.min(e), d.max(e)], steps, "direct")
    } else {
        (flint(n), steps, "fallback")
    }
}

fn verify(n: u64, [p, q]: [u64; 2]) {
    assert!(p < q && p.checked_mul(q) == Some(n));
    for a in [p, q] {
        assert!(matches!(unsafe { a4pair_verdict(0, a) }, 1 | 2));
    }
}

fn bench(path: &str) {
    let file = fs::read_to_string(path).unwrap();
    let mut cases = Vec::new();
    for line in file.lines().skip(1) {
        let (bits, n) = line.split_once('\t').unwrap();
        let n: u64 = n.parse().unwrap();
        assert_eq!(n.ilog2() + 1, bits.parse().unwrap());
        cases.push((bits, n));
    }
    assert_eq!(cases.len(), 144);
    for arm in 0..4 {
        verify(1009 * 1013, extract(black_box(1009 * 1013), arm).0);
    }
    let mut out =
        String::from("pass\tslot\tbits\tn\tarm\tp\tq\tsource\tsteps\textract_ns\tcomplete_ns\n");
    for pass in 0..3 {
        for k in 0..cases.len() {
            let idx = (37 * k + 11 * pass) % cases.len();
            let (bits, n) = cases[idx];
            for slot in 0..4 {
                let arm = (idx + pass + slot) % 4;
                let start = Instant::now();
                let (pair, steps, source) = black_box(extract(black_box(n), black_box(arm)));
                let extraction = start.elapsed().as_nanos();
                verify(black_box(n), black_box(pair));
                let inclusive = start.elapsed().as_nanos();
                writeln!(out,"{pass}\t{slot}\t{bits}\t{n}\t{}\t{}\t{}\t{source}\t{steps}\t{extraction}\t{inclusive}",ARMS[arm],pair[0],pair[1]).unwrap();
            }
        }
    }
    print!("{out}");
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    match args[1].as_str() {
        "panel" => panel(&args[2], &args[3]),
        "check" => check(),
        "bench" => bench(&args[2]),
        _ => panic!("expected panel inputs.tsv labels.tsv | check | bench inputs.tsv"),
    }
}
