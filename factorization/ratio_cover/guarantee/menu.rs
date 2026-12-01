//! Reusable bounded-ratio Lehman schedules. Build with rustc -O --edition=2021.
use std::mem::size_of;
use std::time::Instant;

#[derive(Clone, Copy)]
struct Center {
    a: u64,
    b: u64,
}

#[derive(Clone, Copy)]
struct Row {
    k: u32,
    count: u32,
}

// h=b+d and t=a+c for a neighboring Farey pair. A candidate j is included if
// j*t*(a*h+b*t+2*sqrt(a*b*t*h)) <= 2X. The sign check precedes squaring.
fn cell_count(x: u64, center: Center, t: u64, h: u64) -> u32 {
    let ah = u128::from(center.a) * u128::from(h);
    let bt = u128::from(center.b) * u128::from(t);
    let t = u128::from(t);
    let twice_x = 2 * u128::from(x);
    let includes = |j: u64| {
        let scale = u128::from(j) * t;
        let rational = scale * (ah + bt);
        rational <= twice_x && (twice_x - rational).pow(2) >= 4 * scale.pow(2) * ah * bt
    };
    // Estimate the width, then certify both integer boundaries exactly.
    let denominator = t as f64 * ((ah as f64).sqrt() + (bt as f64).sqrt()).powi(2);
    let mut last = (twice_x as f64 / denominator) as u64;
    while !includes(last) {
        last -= 1;
    }
    while includes(last + 1) {
        last += 1;
    }
    u32::try_from(last + 1).unwrap()
}

struct Menu {
    rows: Vec<Row>,
    edges: usize,
    scratch_bytes: usize,
}

fn build(x: u64, q: u64) -> Menu {
    assert!(x <= 1 << 30 && q >= 1 && q <= 46_340 && 2 * q < x);
    // Slot 0 marks an absent multiplier. Each active k stores its prefix length.
    let mut widths = vec![0_u32; (2 * q * q + 1) as usize];
    let mut left = Center { a: 1, b: 1 };
    let mut right = Center { a: q + 1, b: q };
    let mut edges = 0;
    loop {
        let (t, h) = (left.a + right.a, left.b + right.b);
        debug_assert_eq!(left.b * right.a - left.a * right.b, 1);
        debug_assert!(h > q);
        for center in [left, right] {
            let width = &mut widths[(center.a * center.b) as usize];
            *width = (*width).max(cell_count(x, center, t, h));
        }
        edges += 1;
        if right.b == 1 {
            assert_eq!(right.a, 2);
            break;
        }
        let multiplier = (q + left.b) / right.b;
        let next = Center {
            a: multiplier * right.a - left.a,
            b: multiplier * right.b - left.b,
        };
        (left, right) = (right, next);
    }
    let scratch_bytes = widths.capacity() * size_of::<u32>();
    let present = widths.iter().filter(|&&count| count != 0).count();
    let mut rows = Vec::with_capacity(present);
    for (k, count) in widths.into_iter().enumerate() {
        if count > 0 {
            rows.push(Row { k: k as u32, count });
        }
    }
    Menu {
        rows,
        edges,
        scratch_bytes,
    }
}

fn dirichlet_count(x: u64, q: u64, k: u32) -> u64 {
    let cap_squared = u128::from(x).pow(2) / (4 * u128::from(q).pow(4) * u128::from(k));
    1 + cap_squared.isqrt() as u64
}

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

// Complete fixed-layer extraction. Only N and the precomputed public table enter.
fn split(n: u64, rows: &[Row]) -> Option<(u64, u64)> {
    let mut visited = 0;
    for row in rows {
        let product = 4 * u128::from(n) * u128::from(row.k);
        let start = product.isqrt();
        let start = start + u128::from(start * start < product);
        for offset in 0..row.count {
            visited += 1;
            let s = start + u128::from(offset);
            let delta = s * s - product;
            let d = delta.isqrt();
            if d * d == delta {
                let factor = gcd(((s + d) / 2 % u128::from(n)) as u64, n);
                if factor > 1 && factor < n {
                    return Some((factor, visited));
                }
            }
        }
    }
    None
}

fn primes(lo: u64, hi: u64) -> Vec<u64> {
    (lo..=hi)
        .filter(|&n| n >= 2 && (2..=n.isqrt()).all(|d| n % d != 0))
        .collect()
}

fn check(x: u64, q: u64, menu: &Menu) -> (usize, u64, u64) {
    // Independently enumerate all reduced pairs to check Farey membership.
    let mut expected = vec![false; (2 * q * q + 1) as usize];
    for b in 1..=q {
        for a in b..=2 * b {
            if gcd(a, b) == 1 {
                expected[(a * b) as usize] = true;
            }
        }
    }
    assert_eq!(
        expected.iter().filter(|&&used| used).count(),
        menu.rows.len()
    );
    for row in &menu.rows {
        assert!(expected[row.k as usize]);
        assert!(u64::from(row.count) <= dirichlet_count(x, q, row.k));
    }
    let mut calls = Vec::new();
    let primes = primes(x, 2 * x);
    for (i, p) in primes.iter().enumerate() {
        for &r in &primes[i + 1..] {
            let (factor, count) = split(p * r, &menu.rows).expect("prime pair uncovered");
            assert!(factor == *p || factor == r);
            calls.push(count);
        }
    }
    calls.sort_unstable();
    (
        calls.len(),
        calls[(calls.len() - 1) / 2],
        *calls.last().unwrap(),
    )
}

fn check_cell_endpoints() {
    // Make both boundary factors integers, then obtain the true floor from the
    // original square equation independently of the rationalized comparison.
    for b in 1..=12 {
        for a in b..=2 * b {
            for d in 1..=12 {
                for c in d..=2 * d {
                    if b * c != 1 + a * d {
                        continue;
                    }
                    let (t, h) = (a + c, b + d);
                    for multiple in [1, 31, 109, 99_991] {
                        let x = t * multiple;
                        let p = 2 * h * multiple;
                        let q = 2 * x;
                        for center in [Center { a, b }, Center { a: c, b: d }] {
                            let sum = u128::from(center.a * p + center.b * q);
                            let radicand = 4 * u128::from(center.a * center.b) * u128::from(p * q);
                            let root = radicand.isqrt();
                            let expected = 1 + sum - root - u128::from(root * root < radicand);
                            assert_eq!(u128::from(cell_count(x, center, t, h)), expected);
                        }
                    }
                }
            }
        }
    }
}

fn main() {
    check_cell_endpoints();
    for x in [16, 32, 64] {
        check(x, 1, &build(x, 1));
    }
    println!("factor_bits\tX\tQ\tedges\tdense_k\tpruned_k\tdense_tests\tpruned_global_tests\tcell_tests\trow_bytes\tscratch_bytes\tbuild_us\tchecked_pairs\tmedian_tests\tmax_observed_tests");
    for bits in [5, 6, 7, 8, 9, 10, 11, 12, 16, 20, 24, 28, 30] {
        let x = 1u64 << (bits - 1);
        let q = ((x as f64).cbrt() / 2.0f64.sqrt()).round().max(2.0) as u64;
        let started = Instant::now();
        let menu = build(x, q);
        let elapsed = started.elapsed().as_micros();
        let dense_k = (2 * q * q) as u32;
        let dense: u64 = (1..=dense_k).map(|k| dirichlet_count(x, q, k)).sum();
        let global: u64 = menu.rows.iter().map(|r| dirichlet_count(x, q, r.k)).sum();
        let local: u64 = menu.rows.iter().map(|r| u64::from(r.count)).sum();
        let rows = menu.rows.len();
        let bytes = menu.rows.capacity() * size_of::<Row>();
        let verification = if bits <= 11 {
            let (pairs, median, max) = check(x, q, &menu);
            format!("{pairs}\t{median}\t{max}")
        } else {
            "-\t-\t-".to_owned()
        };
        println!("{bits}\t{x}\t{q}\t{}\t{dense_k}\t{rows}\t{dense}\t{global}\t{local}\t{bytes}\t{}\t{elapsed}\t{verification}",menu.edges,menu.scratch_bytes);
    }
}
