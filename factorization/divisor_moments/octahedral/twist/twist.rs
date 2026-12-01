// Use the same scalar arithmetic, Brent checkpoints, batched gcd and recovery.
include!("../quotient.rs");

#[derive(Copy, Clone, Debug)]
pub enum Selection {
    Chart(u64),
    Factor(u64),
    Classical,
}

fn jacobi(mut a: u64, mut n: u64) -> i8 {
    let mut sign = 1;
    while a != 0 {
        let v = a.trailing_zeros();
        a >>= v;
        if v % 2 == 1 && matches!(n % 8, 3 | 5) {
            sign = -sign;
        }
        if a % 4 == 3 && n % 4 == 3 {
            sign = -sign;
        }
        (a, n) = (n % a, a);
    }
    if n == 1 { sign } else { 0 }
}

pub fn select(n: u64) -> Selection {
    for a in 0..=32 {
        let h = a * a + 1;
        match jacobi((n - h % n) % n, n) {
            -1 => return Selection::Chart(a),
            0 => {
                let d = gcd(h, n);
                if 1 < d && d < n {
                    return Selection::Factor(d);
                }
            }
            _ => {}
        }
    }
    Selection::Classical
}

pub fn squared_coordinates((x, y): Point, a: u64, n: u64) -> Point {
    let u = sub(mul(x, x, n), mul(y, y, n), n);
    let xy = mul(x, y, n);
    let v = add(xy, xy, n);
    let c1 = sub(mul(a, u, n), v, n);
    let c2 = add(u, mul(a, v, n), n);
    (mul(c1, c1, n), mul(c2, c2, n))
}

pub fn twist_map(v: Point, a: u64, n: u64) -> Point {
    let (s, t) = squared_coordinates(v, a, n);
    let sum = add(s, t, n);
    let product = mul(s, t, n);
    let e2 = sub(product, mul(sum, sum, n), n);
    let e3 = mul(product, sum, n);
    (mul(e3, e3, n), mul(mul(e2, e2, n), e2, n))
}

pub fn try_twist(n: u64) -> (Option<u64>, usize) {
    assert!(n > 3 && n < 1 << 31 && n % 2 == 1);
    let a = match select(n) {
        Selection::Factor(d) => return (Some(d), 0),
        Selection::Classical => return try_klein(n),
        Selection::Chart(a) => a,
    };
    walk(
        (2, 1),
        |v| {
            let (f, g) = twist_map(v, a, n);
            let z = add(f, 3 * g % n, n);
            (z, add(z, g, n))
        },
        |(x, y), (u, v)| sub(mul(x, v, n), mul(y, u, n), n),
        n,
    )
}
