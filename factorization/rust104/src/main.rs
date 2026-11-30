//! Complete scalar services for public semiprimes below 2^104 with word-size factors.
#![cfg_attr(not(a4pair_native), forbid(unsafe_code))]
#![cfg_attr(a4pair_native, deny(unsafe_code))]
mod cli;
mod curve;
mod reference;

use std::io::{self, BufRead, Write};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;
use std::time::Instant;

#[derive(Debug, Clone, Copy, PartialEq)]
enum Method {
    Direct,
    DirectParallel(usize),
    ResidueParallel(usize),
    Base(u32),
    Residue(u32),
    Suyama(u32),
    FourSerial,
    FourParallel,
}

#[derive(Clone, Copy)]
struct Case {
    seed: u32,
    id: u32,
    bits: u32,
    n: u128,
    p: u64,
    q: u64,
}

#[derive(Clone, Copy)]
struct Answer {
    p: u64,
    q: u64,
    prefix: bool,
    brent: bool,
    trial: bool,
}

fn prime(n: u64) -> bool {
    if n < 2 || n % 2 == 0 {
        return n == 2;
    }
    let mul = |a: u64, b: u64| ((a as u128 * b as u128) % n as u128) as u64;
    let shifts = (n - 1).trailing_zeros();
    'bases: for a in [2, 325, 9375, 28178, 450775, 9780504, 1795265022] {
        let mut base = a % n;
        if base == 0 {
            continue;
        }
        let mut x = 1;
        let mut e = (n - 1) >> shifts;
        while e != 0 {
            if e & 1 != 0 {
                x = mul(x, base);
            }
            e >>= 1;
            if e != 0 {
                base = mul(base, base);
            }
        }
        if x == 1 || x == n - 1 {
            continue;
        }
        for _ in 1..shifts {
            x = mul(x, x);
            if x == n - 1 {
                continue 'bases;
            }
        }
        return false;
    }
    true
}

// Deterministic ordinary Brent walk. Fixed attempts precede exhaustive divisor recovery.
fn backup(n: u128) -> (u128, bool) {
    if n & 1 == 0 {
        return (2, false);
    }
    let ring = curve::Ring::new(n).expect("odd supported modulus");
    for attempt in 1..=12i128 {
        let c = ring.signed(2 * attempt - 1);
        let walk = |x| ring.add(ring.mul(x, x), c);
        let mut y = ring.signed(2 + attempt);
        let mut span = 1usize;
        while span <= 1 << 25 {
            let x = y;
            for _ in 0..span {
                y = walk(y);
            }
            let mut advance = 0;
            let mut saturated = false;
            while advance < span {
                let steps = 128.min(span - advance);
                let saved = y;
                let mut product = ring.signed(1);
                for _ in 0..steps {
                    y = walk(y);
                    product = ring.mul(product, x.abs_diff(y));
                }
                let d = curve::gcd(product, n);
                if d > 1 && d < n {
                    return (d, false);
                }
                if d == n {
                    let mut replay = saved;
                    for _ in 0..steps {
                        replay = walk(replay);
                        let d = curve::gcd(x.abs_diff(replay), n);
                        if d > 1 && d < n {
                            return (d, false);
                        }
                    }
                    saturated = true;
                    break;
                }
                advance += steps;
            }
            if saturated {
                break;
            }
            span *= 2;
        }
    }
    let mut d = 3;
    while d <= n / d {
        if n % d == 0 {
            return (d, true);
        }
        d += 2;
    }
    panic!("input lacks a proper divisor")
}

fn four(n: u128, leg: usize) -> Option<u128> {
    match leg {
        0 => curve::attempt_start(n, 5, 2, 1, 128),
        1 => curve::attempt_start(n, 5, -24, 5, 128),
        2 => curve::attempt_start(n, 5, -3, 1, 128),
        3 => curve::attempt(n, "suyama11", 128),
        _ => unreachable!(),
    }
}

fn four_starts(n: u128, parallel: bool) -> Option<u128> {
    // Replay precisely the same four attempts on both sides, including after a hit.
    let results: [Option<u128>; 4] = if parallel {
        thread::scope(|scope| {
            let workers: [_; 4] = std::array::from_fn(|i| scope.spawn(move || four(n, i)));
            workers.map(|worker| worker.join().expect("curve worker failed"))
        })
    } else {
        std::array::from_fn(|i| four(n, i))
    };
    results.into_iter().flatten().next()
}

fn solve(n: u128, method: Method) -> Answer {
    let prefix = match method {
        Method::Direct | Method::DirectParallel(_) => None,
        Method::ResidueParallel(_) => curve::attempt(n, "residue", 128),
        Method::Base(b) => curve::attempt(n, "base", b),
        Method::Residue(b) => curve::attempt(n, "residue", b),
        Method::Suyama(b) => curve::attempt(n, "suyama11", b),
        Method::FourSerial | Method::FourParallel => four_starts(n, method == Method::FourParallel),
    };
    let mut brent = false;
    let mut trial = false;
    let d = prefix
        .or_else(|| match method {
            Method::DirectParallel(w) | Method::ResidueParallel(w) => {
                reference::split_parallel(n, w)
            }
            _ => reference::split(n),
        })
        .unwrap_or_else(|| {
            brent = true;
            let (d, exhaustive) = backup(n);
            trial = exhaustive;
            d
        });
    assert!(d > 1 && d < n && n % d == 0);
    let a = u64::try_from(d).expect("factor exceeds word size");
    let b = u64::try_from(n / d).expect("cofactor exceeds word size");
    assert!(prime(a) && prime(b) && u128::from(a) * u128::from(b) == n);
    Answer {
        p: a.min(b),
        q: a.max(b),
        prefix: prefix.is_some(),
        brent,
        trial,
    }
}

fn read() -> Vec<Case> {
    let stdin = io::stdin();
    let mut lines = stdin.lock().lines();
    assert_eq!(
        lines.next().unwrap().unwrap(),
        "seed\tid\tbits\tn_hex\tp_hex\tq_hex"
    );
    lines
        .map(|row| {
            let row = row.unwrap();
            let v: Vec<_> = row.split('\t').collect();
            assert_eq!(v.len(), 6);
            let input = Case {
                seed: v[0].parse().unwrap(),
                id: v[1].parse().unwrap(),
                bits: v[2].parse().unwrap(),
                n: u128::from_str_radix(v[3], 16).unwrap(),
                p: u64::from_str_radix(v[4], 16).unwrap(),
                q: u64::from_str_radix(v[5], 16).unwrap(),
            };
            assert!(input.n.ilog2() + 1 == input.bits && input.bits <= 104 && input.p < input.q);
            assert_eq!(input.n, u128::from(input.p) * u128::from(input.q));
            input
        })
        .collect()
}

fn parse(label: &str) -> Method {
    if let Some((prefix, count)) = label.rsplit_once("-p") {
        if matches!(prefix, "direct" | "residue128") {
            let w = count.parse::<usize>().expect("invalid thread count");
            assert!([2, 4, 6, 8, 18].contains(&w));
            return if prefix == "direct" {
                Method::DirectParallel(w)
            } else {
                Method::ResidueParallel(w)
            };
        }
    }
    match label {
        "direct" => Method::Direct,
        "four-serial" => Method::FourSerial,
        "four-parallel" => Method::FourParallel,
        _ => {
            let (key, val) = label.rsplit_once('-').expect("expected policy-bound");
            let b = val.parse().unwrap();
            assert!(b == 64 || b == 128);
            match key {
                "base" => Method::Base(b),
                "residue" => Method::Residue(b),
                "suyama11" => Method::Suyama(b),
                _ => panic!("unknown policy"),
            }
        }
    }
}

fn main() {
    let mut args = std::env::args().skip(1);
    let Some(mode) = args.next() else {
        eprintln!("usage: factor104 split <decimal-N> [workers]");
        std::process::exit(2);
    };
    if mode == "split" {
        match cli::split(args) {
            Ok((p, q)) => println!("{p} {q}"),
            Err(message) => {
                eprintln!("{message}");
                std::process::exit(2);
            }
        }
        return;
    }
    let label = args.next().expect("policy");
    let method = parse(&label);
    let workers: usize = args.next().expect("workers").parse().unwrap();
    let rotation: usize = args.next().expect("rotation").parse().unwrap();
    assert!(args.next().is_none() && workers >= 1 && workers <= 256);
    assert!(mode == "serial" && workers == 1 || mode == "batch" && method != Method::FourParallel);
    let mut cases = read();
    let count = cases.len();
    assert!(count > 0);
    cases.rotate_left(rotation % count);
    let run = |i: usize| {
        let start = Instant::now();
        let answer = solve(cases[i].n, method);
        (i, answer, start.elapsed().as_nanos())
    };
    let start = Instant::now();
    let results = if mode == "serial" {
        (0..count).map(run).collect::<Vec<_>>()
    } else {
        let queue = AtomicUsize::new(0);
        thread::scope(|scope| {
            let handles: Vec<_> = (0..workers)
                .map(|_| {
                    scope.spawn(|| {
                        let mut done = Vec::new();
                        loop {
                            let job = queue.fetch_add(1, Ordering::Relaxed);
                            if job >= count {
                                break;
                            }
                            done.push(run(job));
                        }
                        done
                    })
                })
                .collect();
            handles
                .into_iter()
                .flat_map(|h| h.join().expect("batch worker failed"))
                .collect()
        })
    };
    let elapsed = start.elapsed().as_nanos();
    assert_eq!(results.len(), count);
    let mut out = io::BufWriter::new(io::stdout().lock());
    writeln!(out, "wall_ns\t{elapsed}").unwrap();
    writeln!(
        out,
        "seed\tid\tbits\tn_hex\tp_hex\tq_hex\tprefix\tbrent\ttrial\tjob_ns"
    )
    .unwrap();
    for (i, a, ns) in results {
        let v = cases[i];
        assert_eq!((v.p, v.q), (a.p, a.q));
        writeln!(
            out,
            "{}\t{}\t{}\t{:x}\t{:x}\t{:x}\t{}\t{}\t{}\t{}",
            v.seed, v.id, v.bits, v.n, a.p, a.q, a.prefix as u8, a.brent as u8, a.trial as u8, ns
        )
        .unwrap();
    }
    out.flush().unwrap();
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn word_primality() {
        for n in [0, 1, 4, 9, 2047, 341_550_071_728_321, u64::MAX] {
            assert!(!prime(n));
        }
        for n in [2, 3, 7, 2305843009213693951, 18446744073709551557] {
            assert!(prime(n));
        }
    }

    #[test]
    fn complete_prefix_hits() {
        let q = (1u64 << 61) - 1;
        for p in [3, 5, 7, 523] {
            let n = u128::from(q) * u128::from(p);
            let ans = solve(n, Method::Base(64));
            assert_eq!((ans.p, ans.q), (p, q));
            assert!(ans.prefix && !ans.brent);
        }
    }

    #[test]
    fn backup_proper_divisors() {
        for (p, q) in [(7u128, 13), (65497, 65519), (1048583, 16777259)] {
            let (d, exhaustive) = backup(p * q);
            assert!((d == p || d == q) && !exhaustive);
        }
    }
}
