// Exact finite checks of ordinary and mixed divisor moments.
use std::collections::BTreeMap;

fn pow(mut base: u64, mut exponent: u64, modulus: u64) -> u64 {
    let mut value = 1;
    base %= modulus;
    while exponent > 0 {
        if exponent % 2 == 1 {
            value = value * base % modulus;
        }
        base = base * base % modulus;
        exponent /= 2;
    }
    value
}

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b > 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn legendre(a: u64, ell: u64) -> i64 {
    match pow(a, (ell - 1) / 2, ell) {
        0 => 0,
        1 => 1,
        n if n == ell - 1 => -1,
        _ => unreachable!(),
    }
}

fn power_traces() -> usize {
    let mut checked = 0;
    for ell in [3, 5, 7, 11, 13, 17, 19, 23, 29, 31] {
        for n in 1..ell {
            for j in 1..=2 * (ell - 1) {
                let g = gcd(j, ell - 1);
                let h = (ell - 1) / g;
                let mut fibers = BTreeMap::new();
                let mut expected = BTreeMap::new();
                for a in 1..ell {
                    let b = n * pow(a, ell - 2, ell) % ell;
                    let (u, v) = (pow(a, j, ell), pow(b, j, ell));
                    let trace = (u + v) % ell;
                    *fibers.entry(trace).or_insert(0) += 1;
                    expected.insert(trace, if u == v { g } else { 2 * g });
                    let mut prev = 2;
                    let mut curr = (a + b) % ell;
                    for _ in 1..j {
                        (prev, curr) = (curr, ((a + b) * curr + ell * ell - n * prev) % ell);
                    }
                    assert_eq!(curr, trace);
                    checked += 1;
                }
                assert_eq!(fibers, expected);
                let forced = h == 1 || (h == 2 && pow(n, j, ell) == ell - 1);
                assert_eq!(fibers.len() == 1, forced);
            }
        }
    }
    checked
}

fn lifted_roots() -> usize {
    let mut checked = 0;
    for (ell, max_h) in [(2u64, 7u32), (3, 4), (5, 3), (7, 2), (11, 2)] {
        for h in 1..=max_h {
            let modulus = ell.pow(h);
            let units: Vec<u64> = (1..modulus).filter(|v| v % ell != 0).collect();
            let mut fibers = BTreeMap::new();
            for &a in &units {
                for &b in &units {
                    *fibers
                        .entry((a * b % modulus, (a + b) % modulus))
                        .or_insert(0) += 1;
                }
            }
            for &a in &units {
                for &b in &units {
                    let mut v = 0;
                    let mut diff = a.abs_diff(b);
                    while v < h && diff % ell == 0 {
                        v += 1;
                        diff /= ell;
                    }
                    let count = if h > 2 * v {
                        2 * ell.pow(v)
                    } else {
                        ell.pow(h / 2)
                    };
                    assert_eq!(fibers[&(a * b % modulus, (a + b) % modulus)], count);
                    checked += 1;
                }
            }
        }
    }
    checked
}

fn mixed_moments() -> (usize, usize) {
    let primes: Vec<u64> = (3u64..100)
        .filter(|n| (2..=n.isqrt()).all(|x| n % x != 0))
        .collect();
    let mut inputs = 0;
    let mut comparisons = 0;
    for (i, &p) in primes.iter().enumerate() {
        for &q in &primes[i + 1..] {
            let n = p * q;
            let auxiliaries: Vec<u64> = [3, 5, 7, 11, 13, 17, 19, 23]
                .into_iter()
                .filter(|&ell| legendre(n, ell) == -1)
                .collect();
            if auxiliaries.len() < 2 {
                continue;
            }
            let divisors: Vec<u64> = (1..=n).filter(|d| n % d == 0).collect();
            let weight = |d| {
                auxiliaries
                    .iter()
                    .enumerate()
                    .map(|(i, &ell)| (1i64 << i) * legendre(d, ell))
                    .sum::<i64>()
            };
            let moment: i64 = divisors.iter().map(|&d| weight(d).pow(2)).sum();
            let square = (moment - weight(1).pow(2) - weight(n).pow(2)) / 2;
            let root = square.isqrt();
            assert_eq!(root * root, square);
            let all = (1i64 << auxiliaries.len()) - 1;
            let bits = (all + root) / 2;
            let mask = |d| (weight(d) + all) / 2;
            assert!(bits == mask(p) || bits == mask(q));
            assert_eq!(mask(p) ^ mask(q), all);
            for (i, &u) in auxiliaries.iter().enumerate() {
                for &v in &auxiliaries[i + 1..] {
                    let observed: i64 = divisors
                        .iter()
                        .map(|&d| legendre(d, u) * legendre(d, v))
                        .sum();
                    assert_eq!(
                        observed,
                        if legendre(p, u) == legendre(p, v) {
                            4
                        } else {
                            0
                        }
                    );
                    let signed_prime = |ell: u64| {
                        if ell % 4 == 1 {
                            ell as i64
                        } else {
                            -(ell as i64)
                        }
                    };
                    let disc = (signed_prime(u) * signed_prime(v)).rem_euclid(n as i64) as u64;
                    let represented = (0..n).any(|x| x * x % n == disc);
                    assert_eq!(represented, observed == 4);
                    comparisons += 1;
                }
            }
            inputs += 1;
        }
    }
    (inputs, comparisons)
}

const DISC_ABS: [u64; 9] = [3, 4, 7, 8, 11, 19, 43, 67, 163];

fn split(d: u64, p: u64) -> bool {
    match d {
        4 => p % 4 == 1,
        8 => matches!(p % 8, 1 | 3),
        _ => legendre(p, d) == 1,
    }
}

fn is_principal_norm(n: u64, d: u64) -> bool {
    let b = d % 2;
    (0..=(4 * n / d).isqrt()).any(|y| {
        let four_square = 4 * n - d * y * y;
        let root = four_square.isqrt();
        root * root == four_square && (root + b * y) % 2 == 0
    })
}

fn check_norms() -> usize {
    let primes: Vec<u64> = (3u64..150)
        .filter(|n| (2..=n.isqrt()).all(|x| n % x != 0))
        .collect();
    let mut checked = 0;
    for (i, &p) in primes.iter().enumerate() {
        for &q in &primes[i + 1..] {
            for d in DISC_ABS {
                if d % p == 0 || d % q == 0 {
                    continue;
                }
                assert_eq!(split(d, p) && split(d, q), is_principal_norm(p * q, d));
                checked += 1;
            }
        }
    }
    checked
}

fn panel_norms() {
    let data = include_str!("../reference104/replication-inputs.tsv");
    let mut histogram = [0usize; 10];
    for line in data.lines().skip(1) {
        let row: Vec<_> = line.split('\t').collect();
        let n = u128::from_str_radix(row[3], 16).unwrap();
        let p = u64::from_str_radix(row[4], 16).unwrap();
        let q = u64::from_str_radix(row[5], 16).unwrap();
        assert_eq!(p as u128 * q as u128, n);
        let count = DISC_ABS
            .into_iter()
            .filter(|&d| split(d, p) && split(d, q))
            .count();
        histogram[count] += 1;
    }
    println!("archived_eligible_field_histogram={histogram:?}");
}

fn main() {
    let traces = power_traces();
    let lifts = lifted_roots();
    let norms = check_norms();
    let (inputs, edges) = mixed_moments();
    println!("prime_field_moment_checks={traces} prime_power_fiber_checks={lifts}");
    println!("mixed_second_moment_inputs={inputs} cross_character_residuosity_checks={edges}");
    println!("small_direct_norm_representation_checks={norms}");
    panel_norms();
}
