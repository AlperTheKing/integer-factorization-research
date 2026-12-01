// Count the base-2 prepass on recombinations of the fixed, labelled quartet panel.
use std::collections::{BTreeSet, HashSet};

#[derive(Clone, Copy)]
struct Label {
    p: u64,
    stage1: bool,
    first_pair: Option<usize>,
}

fn mul(a: u64, b: u64, p: u64) -> u64 {
    (u128::from(a) * u128::from(b) % u128::from(p)) as u64
}

fn power(mut base: u64, mut e: u64, p: u64) -> u64 {
    let mut v = 1;
    while e > 0 {
        if e & 1 == 1 {
            v = mul(v, base, p);
        }
        base = mul(base, base, p);
        e >>= 1;
    }
    v
}

fn primes(limit: usize) -> Vec<u64> {
    let mut sieve = vec![true; limit + 1];
    let mut primes = Vec::new();
    for i in 2..=limit {
        if sieve[i] {
            primes.push(i as u64);
            for j in (i * i..=limit).step_by(i) {
                sieve[j] = false;
            }
        }
    }
    primes
}

fn label(p: u64, primes: &[u64], pairs: &[(u64, u64)]) -> Label {
    let mut a = 2;
    for &q in primes.iter().take_while(|&&q| q <= 315) {
        let mut k = q;
        while k * q <= 315 {
            k *= q;
        }
        a = power(a, k, p);
    }
    let first_pair = if a == 1 {
        None
    } else {
        pairs
            .iter()
            .position(|&(m, j)| power(a, 210 * m - j, p) == 1 || power(a, 210 * m + j, p) == 1)
    };
    Label {
        p,
        stage1: a == 1,
        first_pair,
    }
}

// Mask of the labels in the gcd returned by the native plan. Zero means a miss.
fn prepass(q: [Label; 4]) -> usize {
    let mask = |pred: &dyn Fn(Label) -> bool| -> usize {
        q.iter()
            .enumerate()
            .filter(|(_, x)| pred(**x))
            .map(|(i, _)| 1 << i)
            .sum()
    };
    let s1 = mask(&|x| x.stage1);
    if s1 == 15 {
        return 0;
    }
    if s1 > 0 {
        return s1;
    }
    let s2 = mask(&|x| x.first_pair.is_some());
    if s2 != 15 {
        return s2;
    }
    let first = q.iter().filter_map(|x| x.first_pair).min();
    let recovery = mask(&|x| x.first_pair == first);
    if recovery == 15 {
        0
    } else {
        recovery
    }
}

fn main() {
    let primes = primes(15750);
    let pairs: Vec<_> = primes
        .iter()
        .copied()
        .filter(|&q| q > 315)
        .map(|q| {
            let m = (q + 105) / 210;
            (m, (210 * m).abs_diff(q))
        })
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    let mut small = Vec::new();
    let mut large = Vec::new();
    let mut seen = HashSet::new();
    let mut originals = 0;
    let mut native_hits = 0;
    let traces: Vec<_> = include_str!("trace/roots.tsv")
        .lines()
        .skip(1)
        .map(|s| {
            let v: Vec<_> = s.split('\t').collect();
            (v[3] == "pm1", v[8].parse::<u128>().unwrap())
        })
        .collect();
    for row in include_str!("inputs.tsv").lines().skip(1) {
        let v: Vec<_> = row.split('\t').collect();
        if v[2] != "4" {
            continue;
        }
        let q: [Label; 4] = std::array::from_fn(|i| {
            let p: u64 = v[4 + i].parse().unwrap();
            assert!(seen.insert(p));
            assert_eq!(u64::BITS - p.leading_zeros(), if i < 2 { 32 } else { 33 });
            label(p, &primes, &pairs)
        });
        let mask = prepass(q);
        let (hit, g) = traces[v[0].parse::<usize>().unwrap()];
        assert_eq!(mask != 0, hit);
        if hit {
            let selected: Vec<_> = q
                .iter()
                .enumerate()
                .filter(|(i, _)| mask & (1 << i) != 0)
                .map(|(_, x)| u128::from(x.p))
                .collect();
            assert_eq!(selected.iter().product::<u128>(), g);
            native_hits += 1;
        }
        small.extend_from_slice(&q[..2]);
        large.extend_from_slice(&q[2..]);
        originals += 1;
    }
    assert_eq!((originals, small.len(), large.len()), (20, 40, 40));
    let mut eligible = 0;
    let mut splits = 0;
    for (i, &a) in small.iter().enumerate() {
        for &b in &small[..i] {
            // The four-prime product is automatically below 2^130. Compute
            // ceil(2^129/(a*b)) without constructing the 130-bit numerator.
            let x = u128::from(a.p) * u128::from(b.p);
            let limb = 1_u128 << 127;
            let min_y = 4 * (limb / x) + (4 * (limb % x)).div_ceil(x);
            for (j, &c) in large.iter().enumerate() {
                for &d in &large[..j] {
                    if u128::from(c.p) * u128::from(d.p) >= min_y {
                        eligible += 1;
                        splits += usize::from(prepass([a, b, c, d]) != 0);
                    }
                }
            }
        }
    }
    println!("source\tquartets\tpm1_splits");
    println!("native_originals\t{originals}\t{native_hits}");
    println!("eligible_recombinations\t{eligible}\t{splits}");
}
