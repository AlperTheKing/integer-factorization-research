#[path = "../twin_lattice.rs"]
mod lattice;
use lattice::*;
use std::fs;
use std::hint::black_box;
use std::io::{BufWriter, Write};
use std::time::Instant;

#[repr(C)]
#[derive(Default)]
struct WordFactors {
    count: i32,
    exp: [i32; 15],
    primes: [u64; 15],
}
#[link(name = "flint")]
unsafe extern "C" {
    fn n_factor(factors: *mut WordFactors, n: u64, proved: i32);
}
#[link(name = "a4pair")]
unsafe extern "C" {
    fn a4pair_verdict(hi: u64, lo: u64) -> i32;
}

#[derive(Debug, Copy, Clone, PartialEq, Eq)]
struct ResultRow {
    pair: [u64; 2],
    stage: &'static str,
    roots: usize,
    slices: usize,
    tests: usize,
}

fn flint(n: u64) -> ResultRow {
    let mut f = WordFactors::default();
    unsafe { n_factor(&mut f, n, 1) };
    assert_eq!((f.count, f.exp[0], f.exp[1]), (2, 1, 1));
    let a = f.primes[0];
    let b = f.primes[1];
    ResultRow {
        pair: [a.min(b), a.max(b)],
        stage: "flint",
        roots: 0,
        slices: 0,
        tests: 0,
    }
}

fn representation(n: u64) -> (Q, usize) {
    let a = u64::from(n % 8 == 7);
    let rem = n - a * a;
    let mut tested = 0;
    for b in 0..=rem.isqrt() {
        let leftover = rem - b * b;
        for c in 0..=leftover.isqrt() {
            let d2 = leftover - c * c;
            let d = d2.isqrt();
            tested += 1;
            if d * d == d2 {
                return (
                    [Int::from(a), Int::from(b), Int::from(c), Int::from(d)],
                    tested,
                );
            }
        }
    }
    unreachable!("Legendre three-square condition for odd input")
}

fn gcd(mut a: Int, mut b: Int) -> Int {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a.abs()
}
fn content(n: Int, alpha_conj: Q, beta: Q) -> Int {
    mul(beta, alpha_conj).into_iter().fold(n, gcd)
}
fn proper(v: Int, n: Int) -> bool {
    v > 1 && v < n
}

fn twin(n: u64) -> ResultRow {
    let (alpha, roots) = representation(n);
    twin_given(n, alpha, roots)
}

fn twin_given(n: u64, alpha: Q, roots: usize) -> ResultRow {
    let n = Int::from(n);
    let ac = conjugate(alpha);
    let result = |g: Int, stage, slices, tests| {
        let p = g as u64;
        let q = (n / g) as u64;
        ResultRow {
            pair: [p.min(q), p.max(q)],
            stage,
            roots,
            slices,
            tests,
        }
    };
    for axis in 1..4 {
        let mut unit = [0; 4];
        unit[axis] = 1;
        let g = content(n, ac, mul(alpha, unit));
        if proper(g, n) {
            return result(g, "unit", 0, 0);
        }
    }
    let (_, basis) = kernel(alpha);
    let bs = reduce(basis, n);
    let [u, v, _] = bs;
    let a = dot(u, u);
    let h = a * dot(v, v) - dot(u, v).pow(2);
    for val in [a, h] {
        let g = gcd(val, n);
        if proper(g, n) {
            return result(g, "plane", 0, 0);
        }
    }
    let mut divisor = 0;
    let (slices, tests) = visit_shell(bs, n, |beta| {
        divisor = content(n, ac, beta);
        proper(divisor, n)
    });
    if proper(divisor, n) {
        return result(divisor, "search", slices, tests);
    }
    let fallback = flint(n as u64);
    ResultRow {
        stage: "fallback",
        roots,
        slices,
        tests,
        ..fallback
    }
}

fn certify(n: u64, pair: [u64; 2]) {
    assert!(pair[0] < pair[1] && pair[0] * pair[1] == n);
    for p in pair {
        assert!(matches!(unsafe { a4pair_verdict(0, p) }, 1 | 2));
    }
}
fn direct_prime(p: u64) -> bool {
    p > 1 && (2..=p.isqrt()).all(|d| p % d != 0)
}

fn main() {
    let manifest = fs::read_to_string(std::env::args().nth(1).expect("input TSV")).unwrap();
    let mut inputs = Vec::new();
    for row in manifest.lines().skip(1) {
        let x: Vec<_> = row.split('\t').map(|s| s.parse::<u64>().unwrap()).collect();
        if x[0] != 20 {
            continue;
        }
        let pair = [x[2].min(x[3]), x[2].max(x[3])];
        assert!(pair.iter().all(|p| direct_prime(*p)));
        certify(x[1], pair);
        inputs.push((x[1], pair));
    }
    assert_eq!(inputs.len(), 64);
    for f in [flint, twin] {
        certify(55, f(55).pair);
    }
    #[cfg(feature = "free_alpha")]
    let free: Vec<_> = inputs.iter().map(|(n, _)| representation(*n).0).collect();
    let mut rows = Vec::new();
    for pass in 0..6 {
        for k in 0..inputs.len() {
            let idx = (k * 37 + pass * 11) % inputs.len();
            let (n, expected) = inputs[idx];
            for jj in 0..2 {
                let arm = (jj + idx + pass) % 2;
                let start = Instant::now();
                let got = black_box(if arm == 0 {
                    #[cfg(feature = "free_alpha")]
                    {
                        twin_given(black_box(n), black_box(free[idx]), 0)
                    }
                    #[cfg(not(feature = "free_alpha"))]
                    {
                        twin(black_box(n))
                    }
                } else {
                    flint(black_box(n))
                });
                let kernel = start.elapsed().as_nanos();
                certify(black_box(n), black_box(got.pair));
                let total = start.elapsed().as_nanos();
                assert_eq!(got.pair, expected);
                rows.push((pass, n, arm, got, kernel, total));
            }
        }
    }
    let mut out = BufWriter::new(std::io::stdout().lock());
    writeln!(out,"pass\tn\tmethod\tp\tq\tstage\tfour_square_probes\tslices\tprojected_pairs\textract_ns\tcomplete_ns").unwrap();
    for (pass, n, arm, r, k, t) in rows {
        writeln!(
            out,
            "{pass}\t{n}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{k}\t{t}",
            ["twin", "flint"][arm],
            r.pair[0],
            r.pair[1],
            r.stage,
            r.roots,
            r.slices,
            r.tests
        )
        .unwrap();
    }
}
