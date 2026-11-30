//! Principal-form convergents and both unimodular companion progressions.
#![forbid(unsafe_code)]
use std::io::{self, BufRead};

const DENOMINATOR_LIMIT: i128 = 1 << 32;

fn ceil_root(n: i128) -> i128 {
    let a = n.isqrt();
    a + i128::from(a * a != n)
}

#[derive(Default)]
struct Counts {
    convergents: usize,
    eligible: usize,
    progressions: usize,
    visits: usize,
    tests: usize,
    hits: usize,
    factor: i128,
    first_y: i128,
}

fn inspect(n: i128, bound: i128) -> Result<Counts, &'static str> {
    if !(15..(1i128 << 104)).contains(&n) || n % 2 == 0 || n.isqrt().pow(2) == n {
        return Err("expected an odd nonsquare N from 15 through 2^104-1");
    }
    let m = 4 * n;
    let top = (25 * n).isqrt() / 2;
    let a0 = m.isqrt();
    let (mut p, mut d, mut a) = (0, 1, a0);
    let (mut prev_y, mut y) = (0, 1);
    let mut sign = 1;
    let mut out = Counts::default();
    while y <= bound {
        out.convergents += 1;
        p = a * d - p;
        d = (m - p * p) / d;
        let norm = -sign * d;
        let cross = sign * p;
        let low = ceil_root(m + d * d);
        if low <= top && (norm < 0 || norm.isqrt().pow(2) != norm) {
            out.eligible += 1;
            let residues = [cross.rem_euclid(d), (-cross).rem_euclid(d)];
            for (i, &r) in residues.iter().enumerate() {
                if i == 1 && r == residues[0] {
                    continue;
                }
                out.progressions += 1;
                let mut s = low + (r - low).rem_euclid(d);
                while s <= top {
                    out.visits += 1;
                    if (s - n - 1) % 4 == 0 {
                        out.tests += 1;
                        let delta = s * s - m;
                        let root = delta.isqrt();
                        if root * root == delta {
                            let factor = (s - root) / 2;
                            if factor > 1 && n % factor == 0 {
                                out.hits += 1;
                                if out.factor == 0 {
                                    out.factor = factor;
                                    out.first_y = y;
                                }
                            }
                        }
                    }
                    s += d;
                }
            }
        }
        a = (a0 + p) / d;
        (prev_y, y) = (y, a * y + prev_y);
        sign = -sign;
    }
    Ok(out)
}

// Directly recover both columns using the known sum, as an independent oracle
// on tiny generated controls. Coordinates may grow without bound in the search.
fn brute_small(p: i128, q: i128, bound: i128, bound_product: bool) -> bool {
    let m = 4 * p * q;
    for y in 1..=bound {
        for x in ceil_root(m * y * y - (q - p))..=(m * y * y + q - p).isqrt() {
            let norm = x * x - m * y * y;
            if norm == 0 || (norm > 0 && norm.isqrt().pow(2) == norm) {
                continue;
            }
            for s in [p + q, -p - q] {
                for det in [-1, 1] {
                    let u_num = x * s + m * y * det;
                    let z_num = y * s + x * det;
                    if u_num % norm == 0 && z_num % norm == 0 {
                        let (u, z) = (u_num / norm, z_num / norm);
                        assert_eq!(x * z - u * y, det);
                        assert_eq!(x * u - m * y * z, s);
                        if !bound_product || (z != 0 && y * z.abs() <= bound) {
                            return true;
                        }
                    }
                }
            }
        }
    }
    false
}

#[derive(Default)]
struct ProductCounts {
    integral: usize,
    tests: usize,
    hits: usize,
    factor: i128,
}

fn gcd(mut a: i128, mut b: i128) -> i128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

// e=floor(2*k*sqrt(m))-2*k*floor(sqrt(m)), without a large square.
fn offset(s: i128, rem: i128, k: i128) -> i128 {
    let (mut low, mut high) = (0, 2 * k);
    while high - low > 1 {
        let d = (low + high) / 2;
        if 4 * s * k * d + d * d <= 4 * rem * k * k {
            low = d;
        } else {
            high = d;
        }
    }
    low
}

fn products(n: i128, bound: i128) -> ProductCounts {
    let m = 4 * n;
    let base = m.isqrt();
    let rem = m - base * base;
    let high = (25 * n).isqrt() / 2;
    let mut out = ProductCounts::default();
    for k in 1..=bound {
        let e = offset(base, rem, k);
        let j = if e % 2 == 1 { e + 2 } else { e - 1 };
        if (j * j - 1) % (4 * k) != 0 {
            continue;
        }
        out.integral += 1;
        let cross = base * j + (j * j - 1) / (4 * k) - rem * k;
        let sum = cross.abs();
        if sum <= base || sum > high || (sum - n - 1) % 4 != 0 {
            continue;
        }
        out.tests += 1;
        let delta = sum * sum - m;
        let root = delta.isqrt();
        if root * root != delta {
            continue;
        }
        let w = (2 * base * k + j - 1) / 2;
        let y = gcd(w, k);
        let z = k / y;
        assert_eq!((w + 1) % z, 0);
        let (x, u) = ((w + 1) / z, w / y);
        assert_eq!(x * z - u * y, 1);
        let a = (y * cross + x) / z;
        let c = (z * cross - u) / y;
        if a > 0 && a.isqrt().pow(2) == a {
            continue;
        }
        assert_eq!(a * c, delta);
        out.hits += 1;
        out.factor = (sum - root) / 2;
        assert!(out.factor > 1 && n % out.factor == 0);
    }
    out
}

fn control() -> Result<(), &'static str> {
    let primes = [
        3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97,
    ];
    let mut checks = 0;
    for &p in &primes {
        for &q in &primes {
            if p < q && q <= 4 * p {
                for bound in [1, 3, 16, 64] {
                    let out = inspect(p * q, bound)?;
                    let found = brute_small(p, q, bound, false);
                    assert_eq!(out.factor, if found { p } else { 0 });
                    let found_product = brute_small(p, q, bound, true);
                    assert_eq!(
                        products(p * q, bound).factor,
                        if found_product { p } else { 0 }
                    );
                    checks += 1;
                }
            }
        }
    }
    assert_eq!(inspect(451, 18)?.factor, 0);
    assert_eq!(inspect(451, 19)?.factor, 11);
    println!("{checks} controls per bound type passed; 451 splits at denominator 19");
    Ok(())
}

fn main() -> Result<(), String> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args.as_slice() == ["--self-check"] {
        return control().map_err(str::to_owned);
    }
    let all_products = args.as_slice() == ["--products"];
    if !args.is_empty() && !all_products {
        return Err(
            "pass --self-check or --products, or provide one decimal N per input line".into(),
        );
    }
    if all_products {
        println!("n\tbits\tproducts\tintegral\tsquare_tests\thits\tfactor");
    } else {
        println!(
            "n\tbits\tconvergents\teligible\tprogressions\tvisits\tsquare_tests\thits\tfactor\tfirst_denominator"
        );
    }
    for line in io::stdin().lock().lines() {
        let n = line
            .map_err(|e| e.to_string())?
            .trim()
            .parse::<i128>()
            .map_err(|e| e.to_string())?;
        if all_products {
            if !(15..(1i128 << 104)).contains(&n) || n % 2 == 0 || n.isqrt().pow(2) == n {
                return Err("expected an odd nonsquare N from 15 through 2^104-1".into());
            }
            let c = products(n, 2048);
            println!(
                "{n}\t{}\t2048\t{}\t{}\t{}\t{}",
                n.ilog2() + 1,
                c.integral,
                c.tests,
                c.hits,
                c.factor
            );
            continue;
        }
        let c = inspect(n, DENOMINATOR_LIMIT)?;
        println!(
            "{n}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            n.ilog2() + 1,
            c.convergents,
            c.eligible,
            c.progressions,
            c.visits,
            c.tests,
            c.hits,
            c.factor,
            c.first_y
        );
    }
    Ok(())
}
