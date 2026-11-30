//! One warm call per input and method. Each block uses four cyclic orders and
//! their reverses, so every method occupies every position twice. Print all
//! observations; this schedule balances positions, not every carryover pair.
//! Input TSV: n, j, p, q (decimal, tab-separated, with this header).
//! Usage: class-bench [--blocks 1] [--only coeff|direct|compact|flint] < panel.tsv
//! Or: class-bench --flint-batch < panel.tsv (32 mixed batches of 4096 laps).
//! Or: class-bench --precision-panel < panel.tsv (untimed scalar diagnostics).
//! Coefficient precision is internal to FLINT's Hilbert class polynomial API.
//! An isolated process calls only the selected algorithm, including warm-up.
//! Wall and thread CPU clocks bracket the whole computation and factor output.
//! Timer overhead matters for individual calls to the word-size reference.
//! Supported clock and C ABIs: 64-bit Linux and macOS, FLINT on Unix.

#[allow(dead_code)]
#[path = "class_value.rs"]
mod coefficient;
#[allow(dead_code)]
#[path = "class_direct.rs"]
mod direct;

use std::ffi::{c_int, c_long, c_ulong};
use std::hint::black_box;
use std::io::{self, BufRead, BufWriter, Write};
use std::time::Instant;

#[cfg(not(all(
    target_pointer_width = "64",
    any(target_os = "macos", target_os = "linux")
)))]
compile_error!("this FLINT-and-clock ABI requires 64-bit macOS or Linux");
#[cfg(target_os = "linux")]
const THREAD_CLOCK: c_int = 3;
#[cfg(target_os = "macos")]
const THREAD_CLOCK: c_int = 16;

#[repr(C)]
struct Timespec {
    sec: c_long,
    nsec: c_long,
}
#[repr(C)]
#[derive(Default)]
struct WordFactors {
    count: c_int,
    exponents: [c_int; 15],
    primes: [c_ulong; 15],
}
#[link(name = "flint")]
extern "C" {
    fn flint_set_num_threads(n: c_long);
    fn n_factor(factors: *mut WordFactors, n: c_ulong, proved: c_int);
}
extern "C" {
    fn clock_gettime(clock: c_int, t: *mut Timespec) -> c_int;
    fn clock_getres(clock: c_int, t: *mut Timespec) -> c_int;
}

fn thread_ns(read: unsafe extern "C" fn(c_int, *mut Timespec) -> c_int) -> u64 {
    let mut t = Timespec { sec: 0, nsec: 0 };
    assert_eq!(unsafe { read(THREAD_CLOCK, &mut t) }, 0, "thread CPU clock");
    t.sec as u64 * 1_000_000_000 + t.nsec as u64
}

#[derive(Copy, Clone, Debug, PartialEq, Eq)]
enum Method {
    Coeff,
    Direct,
    Compact,
    Flint,
}
use Method::*;
impl Method {
    fn name(self) -> &'static str {
        match self {
            Coeff => "coeff",
            Direct => "direct",
            Compact => "compact",
            Flint => "flint",
        }
    }
}
const ORDERS: [[Method; 4]; 8] = [
    [Coeff, Direct, Compact, Flint],
    [Direct, Compact, Flint, Coeff],
    [Compact, Flint, Coeff, Direct],
    [Flint, Coeff, Direct, Compact],
    [Flint, Compact, Direct, Coeff],
    [Coeff, Flint, Compact, Direct],
    [Direct, Coeff, Flint, Compact],
    [Compact, Direct, Coeff, Flint],
];

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn ordered(a: u64, b: u64) -> [u64; 2] {
    [a.min(b), a.max(b)]
}

struct Output {
    raw: Option<u64>,
    divisor: Option<u64>,
    factors: [u64; 2],
    attempts: Option<usize>,
    valid_shape: bool,
}
fn compute(method: Method, n: u64, j: i64) -> Output {
    if method == Flint {
        // This mirrors n_factor_t from FLINT's limb_types.h. count starts at zero.
        let mut f = WordFactors::default();
        unsafe { n_factor(&mut f, n, 1) };
        return Output {
            raw: None,
            divisor: None,
            attempts: None,
            factors: ordered(f.primes[0], f.primes[1]),
            valid_shape: f.count == 2 && f.exponents[..2] == [1, 1],
        };
    }
    let (raw, attempts) = match method {
        Coeff => (coefficient::class_value(n, j), None),
        Direct | Compact => {
            let (raw, count) = if method == Direct {
                direct::direct_value(n, j)
            } else {
                direct::compact_value(n, j)
            };
            (raw, Some(count))
        }
        Flint => unreachable!(),
    };
    let d = gcd(n, raw);
    Output {
        raw: Some(raw),
        divisor: Some(d),
        attempts,
        factors: ordered(d, n / d),
        valid_shape: true,
    }
}

fn is_prime(n: u64) -> bool {
    n >= 2 && (2..).take_while(|&d| d <= n / d).all(|d| n % d != 0)
}
fn normalized(method: Method, n: u64, j: i64, raw: u64) -> u64 {
    if method == Compact && direct::uses_cube_root(n, j) {
        (raw * raw % n) * raw % n
    } else {
        raw
    }
}
struct Sample {
    method: Method,
    repetition: usize,
    position: usize,
    wall_ns: u128,
    cpu_ns: u64,
    value: Output,
}

fn display(x: Option<u64>) -> String {
    x.map_or_else(|| "-".into(), |n| n.to_string())
}

/// Amortize both clock reads over complete laps through the same 16 inputs.
/// The timed loop includes a store of each complete result for verification.
fn flint_batch(
    lines: impl Iterator<Item = io::Result<String>>,
    out: &mut impl Write,
    laps: usize,
    batches: usize,
) {
    const PANEL_SIZE: usize = 16;
    let mut inputs = Vec::new();
    let mut labels = Vec::new();
    for line in lines {
        let line = line.unwrap();
        let fields: Vec<_> = line.split('\t').collect();
        assert_eq!(fields.len(), 4, "bad input row");
        let n: u64 = fields[0].parse().unwrap();
        let j: i64 = fields[1].parse().unwrap();
        assert!((3..=1_048_575).contains(&n) && n % 2 == 1);
        assert!(!inputs.iter().any(|&(previous, _)| previous == n));
        inputs.push((n, j));
        labels.push((fields[2].to_owned(), fields[3].to_owned()));
    }
    assert_eq!(inputs.len(), PANEL_SIZE);
    let calls = laps * PANEL_SIZE;
    let mut results = vec![[0u64; 2]; calls];
    let run = |(n, j)| {
        let output = black_box(compute(Flint, black_box(n), black_box(j)));
        if output.valid_shape {
            output.factors
        } else {
            [0, 0]
        }
    };
    let warm: Vec<_> = inputs.iter().copied().map(run).collect();
    let mut expected: Vec<[u64; 2]> = Vec::new();
    writeln!(out, "batch\tinputs\tcalls_per_input\tcalls\twall_ns\tthread_cpu_ns\twall_ns_per_call\tthread_cpu_ns_per_call").unwrap();
    for batch in 0..batches {
        let start = batch % PANEL_SIZE;
        let mut indices = std::array::from_fn::<_, PANEL_SIZE, _>(|i| (start + i) % PANEL_SIZE);
        if (batch / PANEL_SIZE) % 2 != 0 {
            indices.reverse();
        }
        let ordered_inputs = indices.map(|i| inputs[i]);
        let cpu = thread_ns(clock_gettime);
        let wall = Instant::now();
        for row in results.chunks_exact_mut(PANEL_SIZE) {
            for (slot, &input) in row.iter_mut().zip(&ordered_inputs) {
                *slot = run(input);
            }
        }
        let wall_ns = wall.elapsed().as_nanos();
        let cpu_ns = thread_ns(clock_gettime) - cpu;
        if expected.is_empty() {
            for ((p, q), &(n, _)) in labels.iter().zip(&inputs) {
                let p: u64 = p.parse().unwrap();
                let q: u64 = q.parse().unwrap();
                assert!(p != q && p.checked_mul(q) == Some(n) && is_prime(p) && is_prime(q));
                expected.push(ordered(p, q));
            }
            assert_eq!(warm, expected, "incorrect warm factors");
        }
        let ordered_expected = indices.map(|i| expected[i]);
        for result in results.chunks_exact(PANEL_SIZE) {
            assert_eq!(
                result,
                ordered_expected,
                "incorrect factors in batch {}",
                batch + 1
            );
        }
        writeln!(
            out,
            "{}\t{PANEL_SIZE}\t{laps}\t{calls}\t{wall_ns}\t{cpu_ns}\t{:.6}\t{:.6}",
            batch + 1,
            wall_ns as f64 / calls as f64,
            cpu_ns as f64 / calls as f64
        )
        .unwrap();
    }
}

#[cfg(test)]
mod benchmark_tests {
    use super::*;

    #[test]
    fn every_method_occupies_every_position_twice() {
        for method in ORDERS[0] {
            for slot in 0..4 {
                assert_eq!(ORDERS.iter().filter(|row| row[slot] == method).count(), 2);
            }
            assert!(ORDERS
                .iter()
                .all(|row| row.iter().filter(|&&m| m == method).count() == 1));
        }
    }

    #[test]
    fn small_complete_outputs_without_timing() {
        unsafe { flint_set_num_threads(1) };
        for (n, j, factors) in [(35, 0, [5, 7]), (35, 1728, [5, 7]), (77, 0, [7, 11])] {
            let expected = coefficient::class_value(n, j);
            for method in ORDERS[0] {
                let answer = compute(method, n, j);
                assert!(answer.valid_shape);
                assert_eq!(answer.factors, factors);
                if let Some(h) = answer.raw {
                    assert_eq!(normalized(method, n, j, h), expected);
                    assert_eq!(answer.divisor, Some(gcd(n, expected)));
                }
            }
        }
    }
}

fn main() {
    let batch_mode = std::env::args().skip(1).eq(["--flint-batch"]);
    let precision_mode = std::env::args().skip(1).eq(["--precision-panel"]);
    let (mut only, mut blocks) = (None, 1usize);
    let mut args = std::env::args().skip(1);
    while let Some(arg) = args.next() {
        match arg.as_str() {
            "--flint-batch" if batch_mode => (),
            "--precision-panel" if precision_mode => (),
            "--blocks" => blocks = args.next().expect("missing block count").parse().unwrap(),
            "--only" => {
                let name = args.next().expect("missing method");
                only = Some(
                    *ORDERS[0]
                        .iter()
                        .find(|m| m.name() == name)
                        .expect("unknown method"),
                );
            }
            _ => panic!("unknown option {arg}"),
        }
    }
    assert!(blocks > 0);
    let mut out = BufWriter::new(io::stdout().lock());
    let mut lines = io::stdin().lock().lines();
    assert_eq!(
        lines.next().expect("missing TSV header").unwrap(),
        "n\tj\tp\tq"
    );
    if !precision_mode {
        unsafe { flint_set_num_threads(1) };
        eprintln!(
            "thread_cpu_clock=CLOCK_THREAD_CPUTIME_ID reported_resolution_ns={}",
            thread_ns(clock_getres)
        );
    }
    if batch_mode {
        flint_batch(lines, &mut out, 4096, 32);
        return;
    }
    if precision_mode {
        writeln!(out, "n\tj\tdegree\torbit_count\tfull_start_bits\tcompact_start_bits").unwrap();
    } else {
        writeln!(out, "n\tj\tbits\trepetition\tposition\tmethod\twall_ns\tthread_cpu_ns\traw_residue\tgcd\tfactor_lo\tfactor_hi\tprecision_attempts").unwrap();
    }
    for (index, line) in lines.enumerate() {
        let line = line.unwrap();
        let fields: Vec<_> = line.split('\t').collect();
        assert_eq!(fields.len(), 4, "bad input row");
        let n: u64 = fields[0].parse().unwrap();
        let j: i64 = fields[1].parse().unwrap();
        assert!((3..=1_048_575).contains(&n) && n % 2 == 1);
        if precision_mode {
            let (degree, orbits, full, compact) = direct::precision_profile(n, j);
            writeln!(out, "{n}\t{j}\t{degree}\t{orbits}\t{full}\t{compact}").unwrap();
            continue;
        }
        let enabled = |m: &Method| only.is_none() || only == Some(*m);
        let warm: Vec<_> = ORDERS[index % 8]
            .into_iter()
            .filter(enabled)
            .map(|m| (m, black_box(compute(m, n, j))))
            .collect();
        let mut samples = Vec::new();
        for rep in 0..blocks * ORDERS.len() {
            for (slot, m) in ORDERS[(index + rep) % ORDERS.len()]
                .into_iter()
                .filter(enabled)
                .enumerate()
            {
                let cpu = thread_ns(clock_gettime);
                let wall = Instant::now();
                let value = black_box(compute(m, black_box(n), black_box(j)));
                let wall_ns = wall.elapsed().as_nanos();
                let cpu_ns = thread_ns(clock_gettime) - cpu;
                samples.push(Sample {
                    method: m,
                    repetition: rep + 1,
                    position: slot + 1,
                    wall_ns,
                    cpu_ns,
                    value,
                });
            }
        }
        // Labels are consumed only after the last timed call for this input.
        let p: u64 = fields[2].parse().unwrap();
        let q: u64 = fields[3].parse().unwrap();
        assert!(p != q && p.checked_mul(q) == Some(n) && is_prime(p) && is_prime(q));
        let mut class_residue = None;
        for (method, v) in warm
            .iter()
            .map(|(m, v)| (*m, v))
            .chain(samples.iter().map(|s| (s.method, &s.value)))
        {
            assert!(
                v.valid_shape && v.factors == ordered(p, q),
                "incorrect factors at {n},{j},{method:?}"
            );
            if let Some(raw) = v.raw {
                assert!(raw < n);
                let h = normalized(method, n, j, raw);
                assert_eq!(v.divisor, Some(gcd(n, h)), "inconsistent gcd at {n},{j}");
                assert_eq!(
                    h,
                    *class_residue.get_or_insert(h),
                    "residue mismatch at {n},{j}"
                );
            }
        }
        let bits = 64 - n.leading_zeros();
        for s in samples {
            let v = s.value;
            writeln!(
                out,
                "{n}\t{j}\t{bits}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
                s.repetition,
                s.position,
                s.method.name(),
                s.wall_ns,
                s.cpu_ns,
                display(v.raw),
                display(v.divisor),
                v.factors[0],
                v.factors[1],
                display(v.attempts.map(|i| i as u64))
            )
            .unwrap();
        }
    }
}
