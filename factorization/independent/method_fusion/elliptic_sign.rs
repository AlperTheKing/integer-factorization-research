// Check a positive, small QS row and compare two signed tripling endpoints.
use std::env;

type Point = (i128, i128);

fn gcd(mut a: i128, mut b: i128) -> i128 {
    while b != 0 {
        (a, b) = (b, a.rem_euclid(b));
    }
    a.abs()
}

fn inverse(value: i128, n: i128) -> Result<i128, String> {
    let (mut a, mut b) = (n, value.rem_euclid(n));
    let (mut x, mut y) = (0, 1);
    while b != 0 {
        let quo = a / b;
        (a, b) = (b, a - quo * b);
        (x, y) = (y, x - quo * y);
    }
    if a == 1 {
        Ok(x.rem_euclid(n))
    } else {
        Err(format!("nonunit elliptic or sieve denominator, gcd {a}"))
    }
}

fn triple(p: Point, n: i128) -> Result<Point, String> {
    let (x, y) = p;
    let tangent = ((3 * x * x - 1).rem_euclid(n) * inverse(2 * y, n)?).rem_euclid(n);
    let x2 = (tangent * tangent - 2 * x).rem_euclid(n);
    let y2 = (tangent * (x - x2) - y).rem_euclid(n);
    let chord = ((y2 - y) * inverse(x2 - x, n)?).rem_euclid(n);
    let x3 = (chord * chord - x2 - x).rem_euclid(n);
    let y3 = (chord * (x - x3) - y).rem_euclid(n);
    Ok((x3, y3))
}

fn main() -> Result<(), String> {
    let values: Result<Vec<i128>, _> = env::args()
        .skip(1)
        .map(|s| s.parse::<u32>().map(i128::from))
        .collect();
    let args = values.map_err(|e| e.to_string())?;
    let [n, k, u, d, s, t, h] = args[..] else {
        return Err("usage: elliptic-sign N k u d s t h (32-bit nonnegative integers)".into());
    };
    if n <= 1 || d == 0 || s == 0 || h == 0 || gcd(46, n) != 1 {
        return Err("require a regular odd modulus and nonzero square factors".into());
    }
    if u * u - k * n != d * s * s || t * t * t - t + 1 != d * h * h {
        return Err("sieve row or elliptic square class does not match".into());
    }
    let r = (u * inverse(s, n)?).rem_euclid(n);
    let a = triple((0, 1), n)?;
    let b = triple((t.rem_euclid(n), (h * r).rem_euclid(n)), n)?;
    let x_gcd = gcd(a.0 - b.0, n);
    println!("sqrt={r} 3P={a:?} 3Q={b:?} x_gcd={x_gcd}");
    if x_gcd == n && gcd(2 * a.1, n) == 1 {
        println!("signed_gcds={} {}", gcd(a.1 - b.1, n), gcd(a.1 + b.1, n));
    }
    Ok(())
}
