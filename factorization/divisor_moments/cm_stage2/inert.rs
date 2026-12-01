// Label-only population audit for the fixed single-curve ECM schedule.
// Count admissible orders of a uniform post-stage-one point, without sampling curves.
use std::{collections::BTreeMap, fs};
fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn prime(a: u64) -> bool {
    a >= 2 && (2..=a.isqrt()).all(|d| a % d != 0)
}
fn residual_order(mut n: u64) -> u64 {
    for p in (2..=47).filter(|p| prime(*p)) {
        let mut power = p;
        while power * p <= 47 {
            power *= p;
        }
        n /= gcd(n, power);
    }
    n
}
fn admissible(d: u64) -> bool {
    (1..=20).any(|k| {
        [1, 7, 11, 13]
            .iter()
            .any(|j| (30 * k + j) % d == 0 || (30 * k - j) % d == 0)
    })
}
fn main() {
    let text = fs::read_to_string(std::env::args().nth(1).expect("pass labels.tsv")).unwrap();
    let phi: Vec<_> = (0..=613)
        .map(|d| (1..=d).filter(|k| gcd(*k, d) == 1).count() as u64)
        .collect();
    let orders: Vec<u64> = (1..=613).filter(|d| admissible(*d)).collect();
    let mut groups = BTreeMap::<u64, ([u64; 3], f64)>::new();
    for row in text.lines().skip(1) {
        let v: Vec<u64> = row.split('\t').map(|w| w.parse().unwrap()).collect();
        assert_eq!(v.len(), 4);
        assert_eq!(v[1], v[2] * v[3]);
        let inert = v[2..].iter().filter(|r| *r % 3 == 2).count();
        let (bins, sum) = groups.entry(v[0]).or_default();
        bins[inert] += 1;
        for &p in &v[2..] {
            assert!(prime(p));
            if p % 3 != 2 {
                continue;
            }
            let r = residual_order(p + 1);
            let count = orders
                .iter()
                .filter(|d| r % **d == 0)
                .map(|&d| phi[d as usize])
                .sum::<u64>();
            assert!(count <= r);
            *sum += count as f64 / r as f64;
        }
    }
    println!(
        "bits\tzero_inert\tone_inert\ttwo_inert\tinert_factor_occurrences\tmean_uniform_point_probability"
    );
    for (bits, ([zero, one, two], sum)) in groups {
        let entries = one + 2 * two;
        println!(
            "{bits}\t{zero}\t{one}\t{two}\t{entries}\t{:.6}",
            sum / entries as f64
        );
    }
}
