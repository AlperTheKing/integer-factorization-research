use std::collections::BTreeSet;

type Gauss = (i64, i64);
type Quaternion = [i64; 4];

fn norm(z: Gauss) -> i64 {
    z.0 * z.0 + z.1 * z.1
}
fn conj(z: Gauss) -> Gauss {
    (z.0, -z.1)
}
fn mul(a: Gauss, b: Gauss) -> Gauss {
    (a.0 * b.0 - a.1 * b.1, a.0 * b.1 + a.1 * b.0)
}
fn add(a: Gauss, b: Gauss) -> Gauss {
    (a.0 + b.0, a.1 + b.1)
}
fn sub(a: Gauss, b: Gauss) -> Gauss {
    (a.0 - b.0, a.1 - b.1)
}
fn nearest(x: i64, d: i64) -> i64 {
    (x + d / 2).div_euclid(d)
}

fn gaussian_gcd_norm(mut a: Gauss, mut b: Gauss) -> i64 {
    while b != (0, 0) {
        let numerator = mul(a, conj(b));
        let d = norm(b);
        let quotient = (nearest(numerator.0, d), nearest(numerator.1, d));
        (a, b) = (b, sub(a, mul(b, quotient)));
    }
    norm(a)
}

fn gcd(mut a: i64, mut b: i64) -> i64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a.abs()
}

fn qmul([a, b, c, d]: Quaternion, [e, f, g, h]: Quaternion) -> Quaternion {
    [
        a * e - b * f - c * g - d * h,
        a * f + b * e + c * h - d * g,
        a * g - b * h + c * e + d * f,
        a * h + b * g - c * f + d * e,
    ]
}

fn vectors(limit: i64) -> Vec<Quaternion> {
    let bound = limit.isqrt();
    let mut result = Vec::new();
    for a in -bound..=bound {
        for b in -bound..=bound {
            for c in -bound..=bound {
                let rest = limit - a * a - b * b - c * c;
                if rest < 0 {
                    continue;
                }
                let d = rest.isqrt();
                if d * d != rest {
                    continue;
                }
                result.push([a, b, c, d]);
                if d != 0 {
                    result.push([a, b, c, -d]);
                }
            }
        }
    }
    result
}

fn main() {
    let mut checked_starts = 0;
    let mut checked_twins = 0;
    let mut proper_twins = 0;
    for n in [9, 15, 21, 35, 45, 49, 55, 63, 65, 77, 85, 91, 105] {
        let shell = vectors(n);
        let mut lines = Vec::new();
        for d in 1..=2 * n {
            if n % (d / gcd(d, 2)) != 0 {
                continue;
            }
            for [a, b, c, e] in vectors(d) {
                let u = (a, b);
                let v = (c, e);
                let first = if u != (0, 0) { u } else { v };
                if first.0 > 0 && first.1 >= 0 && gaussian_gcd_norm(u, v) == 1 {
                    lines.push((u, v, d));
                }
            }
        }
        for &start @ [a, b, c, e] in &shell {
            if a < 0 || a > b || b > c || c > e {
                continue;
            }
            let expected: BTreeSet<_> = shell
                .iter()
                .copied()
                .filter(|v| v.iter().zip(start).map(|(x, y)| x * y).sum::<i64>() == 0)
                .collect();
            let mut actual = BTreeSet::new();
            for &(u, v, d) in &lines {
                let z = (a, b);
                let w = (c, e);
                let left = sub(mul(conj(z), u), mul(w, v));
                let right = add(mul(conj(w), u), mul(z, v));
                if [left.0, left.1, right.0, right.1]
                    .iter()
                    .any(|x| 2 * x % d != 0)
                {
                    continue;
                }
                let t = mul(u, conj(v));
                let numerator = [0, n * (norm(v) - norm(u)), 2 * n * t.1, -2 * n * t.0];
                assert!(numerator.iter().all(|x| x % d == 0));
                let pure = numerator.map(|x| x / d);
                let product = qmul(pure, start);
                assert!(product.iter().all(|x| x % n == 0));
                let twin = product.map(|x| x / n);
                assert!(actual.insert(twin));
                let recovered = qmul(twin, [a, -b, -c, -e]);
                assert_eq!(recovered, pure);
                let content = recovered.into_iter().fold(n, gcd);
                assert_eq!(n / content, d / gcd(d, 2));
                if content > 1 && content < n {
                    proper_twins += 1;
                }
            }
            assert_eq!(actual, expected);
            checked_starts += 1;
            checked_twins += actual.len();
        }
    }
    println!("13 odd norms, {checked_starts} fixed starts, {checked_twins} twins, {proper_twins} proper contents; all sets and denominators match");
}
