//! Exact first- and second-stage coverage using the panel's certified factor labels.
//! The companion check independently operates on N directly.
use std::collections::HashMap;
use std::env;
use std::fs;

const FIRST_BOUND: u64 = 1024;
const BASES: [u64; 5] = [2, 3, 5, 7, 11];

fn primes_through(limit: usize) -> Vec<u64> {
    let mut sieve = vec![true; limit + 1];
    for p in 2..=limit.isqrt() {
        if sieve[p] {
            for j in (p * p..=limit).step_by(p) {
                sieve[j] = false;
            }
        }
    }
    (2..=limit)
        .filter(|&p| sieve[p])
        .map(|p| p as u64)
        .collect()
}

fn power(mut x: u64, mut e: u64, p: u64) -> u64 {
    let multiply = |a: u64, b: u64| (u128::from(a) * u128::from(b) % u128::from(p)) as u64;
    let mut y = 1;
    while e != 0 {
        if e & 1 != 0 {
            y = multiply(y, x);
        }
        x = multiply(x, x);
        e >>= 1;
    }
    y
}

// Every prime order achievable by H divides p-1. Exhaust these divisors even
// beyond the largest bound for which direct prime-by-prime checks are run.
fn possible_orders(mut remaining: u64) -> Vec<u64> {
    let mut result = Vec::new();
    let mut d = 2;
    while d <= remaining / d {
        if remaining % d == 0 {
            if d > FIRST_BOUND {
                result.push(d);
            }
            while remaining % d == 0 {
                remaining /= d;
            }
        }
        d = if d == 2 { 3 } else { d + 2 };
    }
    if remaining > FIRST_BOUND {
        result.push(remaining);
    }
    result
}

// ord_p(a^E) can contribute here only if it is 1 or an admitted second-stage prime.
// Return zero for every other order.
fn local_endpoint(p: u64, a: u64, first_powers: &[u64], eligible: &[u64]) -> u64 {
    let mut h = a;
    for &power_of_prime in first_powers {
        h = power(h, power_of_prime, p);
    }
    if h == 1 {
        return 1;
    }
    eligible
        .iter()
        .copied()
        .find(|&ell| power(h, ell, p) == 1)
        .unwrap_or(0)
}

fn witnesses(p: u64, q: u64, left: u64, right: u64) -> String {
    if left == right {
        return "-".to_string();
    }
    if left == 1 || right == 1 {
        return format!("1:{:x}", if left == 1 { p } else { q });
    }
    let mut list = [(left, p), (right, q)];
    list.sort_unstable();
    list.iter()
        .filter(|(order, _)| *order != 0)
        .map(|(order, factor)| format!("{order}:{factor:x}"))
        .collect::<Vec<_>>()
        .join(",")
}

fn main() {
    let args: Vec<_> = env::args().collect();
    assert_eq!(args.len(), 3, "usage: stage2 PANEL.tsv SPECTRUM.tsv");
    let panel = fs::read_to_string(&args[1]).unwrap();
    let spectrum = fs::read_to_string(&args[2]).unwrap();
    let mut pairs = HashMap::new();
    for row in spectrum.lines().skip(1) {
        let f: Vec<_> = row.split('\t').collect();
        if f[2] == "1024" && f[3] == "all" {
            assert!(pairs.insert(f[1], f[8].parse::<u64>().unwrap()).is_none());
        }
    }
    let primes = primes_through(FIRST_BOUND as usize);
    let powers: Vec<_> = primes
        .iter()
        .map(|&ell| {
            let mut pp = ell;
            while pp <= FIRST_BOUND / ell {
                pp *= ell;
            }
            pp
        })
        .collect();
    println!("bits\tn_hex\tproper_pairs\tbase2\tbase3\tbase5\tbase7\tbase11");
    for row in panel.lines().skip(1) {
        let f: Vec<_> = row.split('\t').collect();
        let p = u64::from_str_radix(f[4], 16).unwrap();
        let q = u64::from_str_radix(f[5], 16).unwrap();
        let n = u128::from_str_radix(f[3], 16).unwrap();
        assert!(p != q && p.min(q) > 11 && u128::from(p) * u128::from(q) == n);
        let ps = possible_orders(p - 1);
        let qs = possible_orders(q - 1);
        print!("{}\t{}\t{}", f[2], f[3], pairs.remove(f[3]).unwrap());
        for a in BASES {
            let left = local_endpoint(p, a, &powers, &ps);
            let right = local_endpoint(q, a, &powers, &qs);
            print!("\t{}", witnesses(p, q, left, right));
        }
        println!();
    }
    assert!(pairs.is_empty());
}
