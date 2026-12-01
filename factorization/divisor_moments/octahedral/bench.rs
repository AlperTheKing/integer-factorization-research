#[allow(dead_code)]
mod quotient;

#[cfg(feature = "klein")]
use quotient::try_klein as candidate;
#[cfg(not(feature = "klein"))]
use quotient::try_octa as candidate;

#[cfg(feature = "klein")]
const PANEL_BITS: &[u32] = &[20, 24, 28];
#[cfg(not(feature = "klein"))]
const PANEL_BITS: &[u32] = &[20, 24];

use std::collections::BTreeSet;
use std::fs;
use std::hint::black_box;
use std::io::{BufWriter, Write};
use std::time::Instant;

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

#[derive(Clone, Copy)]
struct Case {
    bits: u32,
    n: u64,
    factors: [u64; 2],
}

#[derive(Clone, Copy)]
struct Extraction {
    factors: [u64; 2],
    source: &'static str,
    steps: usize,
}

fn ordered(a: u64, b: u64) -> [u64; 2] {
    [a.min(b), a.max(b)]
}

fn flint(n: u64) -> [u64; 2] {
    let mut f = WordFactors::default();
    unsafe { n_factor(&mut f, n, 1) };
    assert_eq!((f.count, f.exponents[0], f.exponents[1]), (2, 1, 1));
    ordered(f.primes[0], f.primes[1])
}

fn extract(arm: usize, n: u64) -> Extraction {
    let (divisor, steps) = match arm {
        0 => candidate(n),
        1 => quotient::try_rho(n),
        2 => {
            return Extraction {
                factors: flint(n),
                source: "flint",
                steps: 0,
            };
        }
        _ => unreachable!(),
    };
    match divisor {
        Some(d) => {
            assert!(d > 1 && d < n && n.is_multiple_of(d));
            Extraction {
                factors: ordered(d, n / d),
                source: "direct",
                steps,
            }
        }
        None => Extraction {
            factors: flint(n),
            source: "fallback",
            steps,
        },
    }
}

fn verify(n: u64, pair: [u64; 2]) {
    assert!(pair[0] < pair[1] && pair[0].checked_mul(pair[1]) == Some(n));
    for p in pair {
        assert!(matches!(unsafe { a4pair_verdict(0, p) }, 1 | 2));
    }
}

fn load_cases(manifest: &str) -> Vec<Case> {
    let mut seen = BTreeSet::new();
    let mut cases = Vec::new();
    for row in manifest.lines().skip(1) {
        let v: Vec<u64> = row.split('\t').map(|s| s.parse().unwrap()).collect();
        let bits = u32::try_from(v[0]).unwrap();
        if !PANEL_BITS.contains(&bits) {
            continue;
        }
        let n = v[1];
        let factors = ordered(v[2], v[3]);
        assert_eq!(n.ilog2() + 1, bits);
        assert_eq!(n % 3, 1);
        assert!(seen.insert(n));
        assert!(
            factors
                .iter()
                .all(|&p| p >= 2 && (2..=p.isqrt()).all(|d| !p.is_multiple_of(d)))
        );
        assert_eq!(factors[0] * factors[1], n);
        cases.push(Case { bits, n, factors });
    }
    for &bits in PANEL_BITS {
        assert_eq!(cases.iter().filter(|c| c.bits == bits).count(), 64);
    }
    cases
}

const ORDERS: [[usize; 3]; 6] = [
    [0, 1, 2],
    [2, 1, 0],
    [1, 2, 0],
    [0, 2, 1],
    [2, 0, 1],
    [1, 0, 2],
];
#[cfg(feature = "klein")]
const NAMES: [&str; 3] = ["klein", "rho", "flint"];
#[cfg(not(feature = "klein"))]
const NAMES: [&str; 3] = ["octa", "rho", "flint"];

fn main() {
    let path = std::env::args().nth(1).expect("input manifest");
    let cases = load_cases(&fs::read_to_string(path).unwrap());
    for arm in 0..3 {
        let n = 1009 * 1013;
        let result = extract(arm, black_box(n));
        verify(n, result.factors);
    }
    let mut rows = Vec::with_capacity(cases.len() * 6 * 3);
    for pass in 0..6 {
        for k in 0..cases.len() {
            let idx = (37 * k + 11 * pass) % cases.len();
            let Case { bits, n, factors } = cases[idx];
            for (slot, arm) in ORDERS[(pass + idx) % 6].into_iter().enumerate() {
                let start = Instant::now();
                let r = black_box(extract(black_box(arm), black_box(n)));
                let extraction = start.elapsed().as_nanos();
                verify(black_box(n), black_box(r.factors));
                let complete = start.elapsed().as_nanos();
                assert_eq!(r.factors, factors);
                rows.push((pass, slot, bits, n, arm, r, extraction, complete));
            }
        }
    }
    let mut out = BufWriter::new(std::io::stdout().lock());
    writeln!(
        out,
        "pass\tslot\tbits\tn\tarm\tp\tq\tsource\tsteps\textract_ns\tcomplete_ns"
    )
    .unwrap();
    for (pass, slot, bits, n, arm, r, extraction, complete) in rows {
        let [p, q] = r.factors;
        writeln!(
            out,
            "{pass}\t{slot}\t{bits}\t{n}\t{}\t{p}\t{q}\t{}\t{}\t{extraction}\t{complete}",
            NAMES[arm], r.source, r.steps
        )
        .unwrap();
    }
}
