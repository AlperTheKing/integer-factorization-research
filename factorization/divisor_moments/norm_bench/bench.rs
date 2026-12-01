use std::collections::BTreeSet;
use std::hint::black_box;
use std::io::{BufWriter, Write};
use std::path::Path;
use std::time::Instant;

const WHEEL: usize = 64 * 5 * 7;
const SECOND: usize = 11 * 13;
const BITS: [u32; 5] = [20, 24, 28, 32, 36];

#[derive(Default)]
#[repr(C)]
struct Factors {
    count: i32,
    exponents: [i32; 15],
    primes: [u64; 15],
}

#[link(name = "flint")]
unsafe extern "C" {
    fn n_factor(out: *mut Factors, n: u64, proved: i32);
}

struct Random(u64);
impl Random {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }
    fn index(&mut self, count: usize) -> usize {
        let m = count as u64;
        let threshold = m.wrapping_neg() % m;
        loop {
            let x = self.next();
            if x >= threshold {
                return (x % m) as usize;
            }
        }
    }
}

#[derive(Clone, Copy)]
struct Case {
    bits: u32,
    n: u64,
    p: u64,
    q: u64,
}
impl Case {
    fn answer(self) -> u64 {
        (self.p + 1) * (self.q + 1) % 3
    }
}

fn primes(bits: u32) -> Vec<u64> {
    let end = 1usize << bits;
    let mut composite = vec![false; end];
    for p in 2..=(end - 1).isqrt() {
        if !composite[p] {
            for v in (p * p..end).step_by(p) {
                composite[v] = true;
            }
        }
    }
    (end / 2..end)
        .filter(|&p| !composite[p])
        .map(|p| p as u64)
        .collect()
}

fn emit_manifest(path: &Path) {
    let mut out = BufWriter::new(std::fs::File::create(path).unwrap());
    writeln!(out, "bits\tn\tp\tq\tsigma_mod_3").unwrap();
    let mut rng = Random(0x9fc7751133ef20b1);
    for bits in BITS {
        let list = primes(bits / 2);
        let mut seen = BTreeSet::new();
        while seen.len() < 64 {
            let a = list[rng.index(list.len())];
            let b = list[rng.index(list.len())];
            let n = a * b;
            if a == b || n.ilog2() + 1 != bits || n % 3 != 1 || !seen.insert(n) {
                continue;
            }
            let row = Case {
                bits,
                n,
                p: a.min(b),
                q: a.max(b),
            };
            writeln!(
                out,
                "{}\t{}\t{}\t{}\t{}",
                bits,
                n,
                row.p,
                row.q,
                row.answer()
            )
            .unwrap();
        }
    }
}

fn read_manifest(path: &Path) -> Vec<Case> {
    let text = std::fs::read_to_string(path).unwrap();
    let mut cases = Vec::new();
    let mut seen = BTreeSet::new();
    for line in text.lines().skip(1) {
        let fields: Vec<u64> = line.split('\t').map(|v| v.parse().unwrap()).collect();
        assert_eq!(fields.len(), 5);
        let c = Case {
            bits: fields[0] as u32,
            n: fields[1],
            p: fields[2],
            q: fields[3],
        };
        assert!(c.p > 3 && c.p < c.q && c.q < 2 * c.p && seen.insert(c.n));
        assert_eq!(c.p * c.q, c.n);
        assert_eq!(c.bits, c.n.ilog2() + 1);
        assert_eq!(c.n % 3, 1);
        assert_eq!(c.answer(), fields[4]);
        for prime in [c.p, c.q] {
            assert!((2..=prime.isqrt()).all(|d| prime % d != 0));
        }
        cases.push(c);
    }
    for bits in BITS {
        assert_eq!(cases.iter().filter(|c| c.bits == bits).count(), 64);
    }
    cases
}

fn squares<const M: usize>() -> [bool; M] {
    let mut table = [false; M];
    for x in 0..M {
        table[x * x % M] = true;
    }
    table
}

struct Wheel {
    classes: Vec<Box<[u16]>>,
    secondary: [bool; SECOND],
}
impl Wheel {
    fn new() -> Self {
        let square = squares::<WHEEL>();
        let y_term: Vec<usize> = (0..WHEEL).map(|y| 3 * y * y % WHEEL).collect();
        let classes = (0..WHEEL)
            .map(|n| {
                (0..WHEEL)
                    .filter(|&y| square[(n + WHEEL - y_term[y]) % WHEEL])
                    .map(|y| y as u16)
                    .collect::<Vec<_>>()
                    .into_boxed_slice()
            })
            .collect();
        Self {
            classes,
            secondary: squares::<SECOND>(),
        }
    }

    fn bytes(&self) -> usize {
        size_of::<Self>()
            + self.classes.capacity() * size_of::<Box<[u16]>>()
            + self
                .classes
                .iter()
                .map(|table| table.len() * size_of::<u16>())
                .sum::<usize>()
    }

    #[inline(never)]
    fn query(&self, n: u64) -> u64 {
        let end = (n / 3).isqrt();
        let candidates = &self.classes[n as usize % WHEEL];
        if candidates.is_empty() {
            return 0;
        }
        for offset in (0..=end).step_by(WHEEL) {
            for &local in candidates.as_ref() {
                let y = offset + u64::from(local);
                if y > end {
                    return 0;
                }
                let delta = n - 3 * y * y;
                if self.secondary[(delta % SECOND as u64) as usize] {
                    let x = delta.isqrt();
                    if x * x == delta {
                        return 1;
                    }
                }
            }
        }
        0
    }
}

#[inline(never)]
fn factor_query(n: u64) -> u64 {
    let mut out = Factors::default();
    unsafe {
        n_factor(&mut out, n, 1);
    }
    let mut sum = 1;
    for i in 0..out.count as usize {
        let p = out.primes[i] % 3;
        let mut term = 1;
        for _ in 0..out.exponents[i] {
            term = (term * p + 1) % 3;
        }
        sum = sum * term % 3;
    }
    sum
}

fn bench(cases: &[Case], path: &Path) {
    let begin = Instant::now();
    let wheel = Wheel::new();
    let setup = begin.elapsed().as_nanos();
    for (n, want) in [(91, 1), (55, 0)] {
        assert_eq!(wheel.query(n), want);
        assert_eq!(factor_query(n), want);
    }
    let mut rows = Vec::new();
    let mut rng = Random(0xc83b70f3d5bb9679);
    for pass in 0..8 {
        let mut indices: Vec<usize> = (0..cases.len()).collect();
        for i in (1..indices.len()).rev() {
            let j = rng.index(i + 1);
            indices.swap(i, j);
        }
        for i in indices {
            let c = cases[i];
            for j in 0..2 {
                let method = (j + i + pass) % 2;
                let n = black_box(c.n);
                let start = Instant::now();
                let value = black_box(if method == 0 {
                    wheel.query(n)
                } else {
                    factor_query(n)
                });
                let elapsed = start.elapsed().as_nanos();
                assert_eq!(value, c.answer());
                rows.push((pass, c, method, value, elapsed));
            }
        }
    }
    let mut out = BufWriter::new(std::fs::File::create(path).unwrap());
    writeln!(out, "pass\tbits\tn\tmethod\tresidue\tns").unwrap();
    for (pass, c, method, value, time) in rows {
        let name = ["norm", "flint"][method];
        writeln!(out, "{pass}\t{}\t{}\t{name}\t{value}\t{time}", c.bits, c.n).unwrap();
    }
    println!(
        "wheel_setup_ns={setup} wheel_resident_bytes={} verified_calls={}",
        wheel.bytes(),
        cases.len() * 16
    );
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    match args[1].as_str() {
        "manifest" => emit_manifest(Path::new(&args[2])),
        "bench" => bench(&read_manifest(Path::new(&args[2])), Path::new(&args[3])),
        _ => panic!("usage: manifest output.tsv | bench manifest.tsv timings.tsv"),
    }
}
