// A selected monic-sieve row on a toy semiprime. This is a certificate, not a timer.
fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn power(mut a: u64, mut e: u64, n: u64) -> u64 {
    a %= n;
    let mut acc = 1;
    while e != 0 {
        if e % 2 == 1 {
            acc = acc * a % n;
        }
        a = a * a % n;
        e /= 2;
    }
    acc
}

fn signed_gcds(a: u64, b: u64, n: u64) -> (u64, u64) {
    (gcd(a.abs_diff(b), n), gcd(a + b, n))
}

fn prime(n: u64) -> bool {
    n >= 2 && (2..).take_while(|d| d * d <= n).all(|d| n % d != 0)
}

fn main() {
    let n = 23_711u64;
    let e = (n - 1) >> (n - 1).trailing_zeros();
    let x = 741;
    let labels = [2, 5, 107, 491];
    let u = labels[0] * labels[1];
    let v = labels[2] * labels[3];
    assert!(labels.into_iter().all(prime));
    assert_eq!(x * x - n, u * v);
    assert_eq!(gcd(x * u * v, n), 1);
    assert_eq!(power(u, e, n), power(v, e, n));
    let t = 7556;
    assert_eq!(v * t % n, u % n);
    assert_eq!(power(t, e, n), 1);

    let y = (v % n) * power(t, (e + 1) / 2, n) % n;
    assert_eq!(y * y % n, x * x % n);
    let (p, q) = signed_gcds(x, y, n);
    assert!(prime(p) && prime(q) && p * q == n);
    for r in [p, q] {
        // Five is prime, so the local order is exactly five.
        assert_ne!(t % r, 1);
        assert_eq!(power(t, 5, r), 1);
    }

    let bases = [1, labels[0], labels[1], labels[2], labels[3], x];
    let images = bases.map(|a| power(a, e, n));
    for (i, &a) in images.iter().enumerate() {
        for &b in &images[i + 1..] {
            assert_eq!(signed_gcds(a, b, n), (1, 1));
        }
    }
    for (i, &a) in labels.iter().enumerate() {
        for &b in &labels[i + 1..] {
            assert_eq!(signed_gcds(power(a * b, e, n), 1, n), (1, 1));
        }
    }

    // h=x/v uses the row itself. Its signed power test is algebraically equivalent.
    let h = 320;
    assert_eq!(v * h % n, x);
    assert_eq!(h * h % n, t);
    assert_eq!(signed_gcds(power(h, e, n), 1, n), (p, q));
    assert_eq!(156 * 156 - n, 25 * 25);
    assert_eq!(signed_gcds(156, 25, n), (p, q));
    assert_eq!(gcd(power(2, 2520, n) - 1, n), q);
    println!("N={n} E={e} x={x} U={u} V={v} t={t} y={y} gcds={p},{q}");
    println!("powers of [1,2,5,107,491,741]: {images:?}");
    println!("all 30 signed raw-base checks and 12 signed product-vs-one checks give 1");
    println!("the normalized row ratio {h}, Fermat at 156, and p-1 at B=9 also split N");
}
