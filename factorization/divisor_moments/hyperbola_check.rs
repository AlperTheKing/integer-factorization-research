// Exact, small-range arithmetic checks for the hyperbola block bounds.
use std::collections::BTreeSet;
type Int = i128;

fn ceil_div(a: Int, b: Int) -> Int {
    -(-a).div_euclid(b)
}

fn gcd(mut a: Int, mut b: Int) -> Int {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn band(n: Int) -> (Int, Int) {
    let hi = n.isqrt();
    let ceil_root = hi + Int::from(hi * hi != n);
    (ceil_div(ceil_root, 2), hi)
}

fn checked_roots(n: Int, a: Int, b: Int, c: Int) -> Vec<Int> {
    if a == 0 {
        return if c != 0 && (b * n) % c == 0 {
            vec![b * n / c]
        } else {
            Vec::new()
        };
    }
    let disc = c * c - 4 * a * b * n;
    if disc < 0 || disc.isqrt().pow(2) != disc {
        return Vec::new();
    }
    let root = disc.isqrt();
    [c - root, c + root]
        .into_iter()
        .filter(|v| v % (2 * a) == 0)
        .map(|v| v / (2 * a))
        .collect()
}

fn local_divisors(n: Int) -> (usize, usize, usize) {
    let (lo, hi) = band(n);
    let mut x = lo;
    let (mut blocks, mut positions, mut divisors) = (0, 0, 0);
    while x <= hi {
        let mut h: Int = 1;
        while n * (h + 1).pow(3) <= x.pow(3) {
            h += 1;
        }
        assert!(n * h.pow(3) <= x.pow(3));
        // Explicit search for a Dirichlet approximant, solely for this check.
        let (a, b) = (1..=h)
            .find_map(|b| {
                let a = (b * n + x * x / 2) / (x * x);
                ((a * x * x - b * n).abs() * h <= x * x).then_some((a, b))
            })
            .unwrap();
        let center_numerator = a * x * x + b * n;
        let end = hi.min(x + h);
        let mut found = BTreeSet::new();
        for c in ceil_div(center_numerator - 2 * x, x)..=(center_numerator + 2 * x) / x {
            for d in checked_roots(n, a, b, c) {
                if d >= x && d <= end && n % d == 0 {
                    found.insert(d);
                }
            }
        }
        let direct: BTreeSet<_> = (x..=end).filter(|d| n % d == 0).collect();
        assert_eq!(found, direct);
        divisors += direct.len();
        positions += (end - x + 1) as usize;
        blocks += 1;
        x = end + 1;
    }
    (blocks, positions, divisors)
}

fn progression_bounds(n: Int, m: Int, h: Int) -> (usize, usize, usize) {
    let (lo, hi) = band(n);
    let (mut windows, mut witnesses, mut point_checks) = (0, 0, 0);
    for z in lo..=hi - 2 * m * h {
        if gcd(z, m) != 1 {
            continue;
        }
        windows += 1;
        let mid = z + m * h;
        let end = z + 2 * m * h;
        let den = 2 * h * z * end;
        for b in 1..=z * mid * end / (n * h * h) {
            let left = ceil_div(2 * h * b * n - m * z * end, den);
            let right = (2 * h * b * n + m * z * end).div_euclid(den);
            for a in left..=right {
                if (a * z * z - b * n).rem_euclid(m) != 0 {
                    continue;
                }
                let values: Vec<_> = (0..=2 * h)
                    .map(|j| {
                        let x = z + m * j;
                        (a * x * x + b * n, x)
                    })
                    .collect();
                let (low, high) =
                    values
                        .iter()
                        .copied()
                        .fold((values[0], values[0]), |(low, high), v| {
                            (
                                if low.0 * v.1 > v.0 * low.1 { v } else { low },
                                if high.0 * v.1 < v.0 * high.1 { v } else { high },
                            )
                        });
                if high.0 * low.1 - low.0 * high.1 > m * m * low.1 * high.1 {
                    continue;
                }
                witnesses += 1;
                for &(_, x) in &values {
                    assert!((a * x * x - b * n).abs() * h <= 33 * m * x * x);
                    point_checks += 1;
                }
            }
        }
    }
    (windows, witnesses, point_checks)
}

fn main() {
    let mut totals = [0; 6];
    for n in (512..=16_384).step_by(19) {
        let (blocks, positions, divisors) = local_divisors(n);
        totals[0] += blocks;
        totals[1] += positions;
        totals[2] += divisors;
    }
    for n in [9991, 10_000, 11_003, 40_109, 65_537] {
        for m in [1, 2, 3, 5, 7] {
            if gcd(n, m) != 1 {
                continue;
            }
            for h in [2, 3, 5, 7] {
                let (windows, witnesses, point_checks) = progression_bounds(n, m, h);
                totals[3] += windows;
                totals[4] += witnesses;
                totals[5] += point_checks;
            }
        }
    }
    println!(
        "short blocks {}, tested positions {}, located divisors {}",
        totals[0], totals[1], totals[2]
    );
    println!(
        "progression windows {}, unit-range witnesses {}, slope inequalities checked {}",
        totals[3], totals[4], totals[5]
    );
}
