// Scalar research kernel for odd, nonsquare semiprimes in (3, 2^31).
pub type Point = (u64, u64);

pub fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn mul(a: u64, b: u64, n: u64) -> u64 {
    a * b % n
}
fn add(a: u64, b: u64, n: u64) -> u64 {
    let s = a + b;
    if s >= n { s - n } else { s }
}
fn sub(a: u64, b: u64, n: u64) -> u64 {
    if a >= b { a - b } else { a + n - b }
}
fn inv(a: u64, n: u64) -> u64 {
    let (mut r, mut b) = (n as i64, a as i64);
    let (mut x, mut y) = (0i64, 1i64);
    while b != 0 {
        let q = r / b;
        (r, b) = (b, r - q * b);
        (x, y) = (y, x - q * y);
    }
    assert_eq!(r, 1);
    x.rem_euclid(n as i64) as u64
}

fn four_squares(n: u64) -> [u64; 4] {
    let a = u64::from(n % 8 == 7);
    let residual = n - a * a;
    for b in 0..=residual.isqrt() {
        let pair_norm = residual - b * b;
        for c in (0..=pair_norm.isqrt()).rev() {
            let sq = pair_norm - c * c;
            let d = sq.isqrt();
            if d * d == sq {
                return [a, b, c, d];
            }
        }
    }
    unreachable!("three-square theorem")
}

// The complex quotient (a+bi)/(c+di) has norm -1 modulo n.
fn chart(n: u64) -> Result<Point, u64> {
    let q = four_squares(n);
    for (i, j, k, l) in [
        (0, 1, 2, 3),
        (0, 2, 1, 3),
        (0, 3, 1, 2),
        (2, 3, 0, 1),
        (1, 3, 0, 2),
        (1, 2, 0, 3),
    ] {
        let (a, b, c, d) = (q[i], q[j], q[k], q[l]);
        let norm = (c * c + d * d) % n;
        let g = gcd(norm, n);
        if g > 1 && g < n {
            return Err(g);
        }
        if g != 1 {
            continue;
        }
        let u = inv(norm, n);
        let s = mul((a * c + b * d) % n, u, n);
        let t = mul(sub(b * c % n, a * d % n, n), u, n);
        debug_assert_eq!(add(mul(s, s, n), mul(t, t, n), n), n - 1);
        return Ok((s, t));
    }
    unreachable!("a primitive odd nonsquare norm has a nonzero pair norm")
}

// Homogeneous octahedral invariant e3^2/e2^3 of three squared coordinates.
pub fn quotient((x, y): Point, (s, t): Point, n: u64) -> Point {
    let xx = mul(x, x, n);
    let yy = mul(y, y, n);
    let xy = mul(x, y, n);
    let first = add(xx, yy, n);
    let second = add(mul(add(s, s, n), xy, n), mul(t, sub(yy, xx, n), n), n);
    let a = mul(first, first, n);
    let b = mul(second, second, n);
    let sum = add(a, b, n);
    let ab = mul(a, b, n);
    let e2 = sub(ab, mul(sum, sum, n), n);
    // e3 = -ab*(a+b); its sign disappears on squaring.
    let e3 = mul(ab, sum, n);
    (mul(e3, e3, n), mul(mul(e2, e2, n), e2, n))
}

// Brent checkpoints with identical batch/recovery rules for both maps.
fn walk<T: Copy>(
    initial: T,
    mut step: impl FnMut(T) -> T,
    mut difference: impl FnMut(T, T) -> u64,
    n: u64,
) -> (Option<u64>, usize) {
    let mut moving = initial;
    let mut span = 1usize;
    let mut calls = 0;
    const CAP: usize = 384;
    while calls < CAP {
        let anchor = moving;
        let remaining = span.min(CAP - calls);
        for k in (0..remaining).step_by(8) {
            let batch = (remaining - k).min(8);
            let mut ds = [0; 8];
            let mut product = 1;
            for d in &mut ds[..batch] {
                moving = step(moving);
                calls += 1;
                *d = difference(anchor, moving);
                product = mul(product, *d, n);
            }
            let g = gcd(product, n);
            if g == n {
                let split = ds[..batch]
                    .iter()
                    .map(|d| gcd(*d, n))
                    .find(|h| *h > 1 && *h < n);
                if split.is_some() || ds[..batch].contains(&0) {
                    return (split, calls);
                }
                unreachable!("separate prime hits in the batch imply a proper divisor")
            }
            if g > 1 {
                return (Some(g), calls);
            }
        }
        span *= 2;
    }
    (None, calls)
}

pub fn try_octa(n: u64) -> (Option<u64>, usize) {
    assert!(3 < n && n < (1 << 31) && n % 2 == 1);
    let params = match chart(n) {
        Ok(params) => params,
        Err(g) => return (Some(g), 0),
    };
    walk(
        (2, 1),
        |v| {
            let (a, b) = quotient(v, params, n);
            // A determinant-one projective relabeling, with a finite value at infinity.
            let z = add(a, 3 * b % n, n);
            (z, add(z, b, n))
        },
        |(x, y), (u, v)| sub(mul(x, v, n), mul(y, u, n), n),
        n,
    )
}

pub fn try_rho(n: u64) -> (Option<u64>, usize) {
    assert!(3 < n && n < (1 << 31) && n % 2 == 1);
    walk(2, |x| add(mul(x, x, n), 3, n), |x, y| x.abs_diff(y), n)
}

// Klein's rational octahedral invariant. No four-square parameters are needed.
pub fn klein_quotient((x, y): Point, n: u64) -> Point {
    let fourth = |w| {
        let sq = mul(w, w, n);
        mul(sq, sq, n)
    };
    let a = fourth(x);
    let b = fourth(y);
    let ab = mul(a, b, n);
    let dif = sub(a, b, n);
    let v = mul(dif, dif, n);
    let u = add(v, 16 * ab % n, n);
    (mul(mul(u, u, n), u, n), mul(ab, mul(v, v, n), n))
}
pub fn try_klein(n: u64) -> (Option<u64>, usize) {
    assert!(3 < n && n < (1 << 31) && n % 2 == 1);
    walk(
        (2, 1),
        |v| {
            let (a, b) = klein_quotient(v, n);
            let z = add(a, 3 * b % n, n);
            (z, add(z, b, n))
        },
        |(x, y), (u, v)| sub(mul(x, v, n), mul(y, u, n), n),
        n,
    )
}
