// Input-only example and retrospective census on the archived 72--104 bit panel.
use std::io::{self, BufRead};

type Element = (i128, i128);
// 1, w, w^2 in the integral basis (1,w), where w^2+w+1=0.
const ROOTS: [Element; 3] = [(1, 0), (0, 1), (-1, -1)];

fn gcd(a: i128, b: i128) -> i128 {
    let (mut a, mut b) = (a.abs(), b.abs());
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn inverse(a: i128, n: i128) -> i128 {
    let (mut r, mut s) = (n, a.rem_euclid(n));
    let (mut u, mut v) = (0, 1);
    while s != 0 {
        let k = r / s;
        (r, s) = (s, r - k * s);
        (u, v) = (v, u - k * v);
    }
    assert_eq!(r, 1);
    u.rem_euclid(n)
}

fn coefficient_gcd(n: i128, (a, b): Element, (c, d): Element) -> i128 {
    gcd(n, gcd(a - c, b - d))
}

// Used only in the modulus-35 example.
fn small_product((a, b): Element, (c, d): Element, n: i128) -> Element {
    (
        (a * c - b * d).rem_euclid(n),
        (a * d + b * c - b * d).rem_euclid(n),
    )
}

fn toy() {
    let n = 35;
    let alpha = (9, 1);
    let norm = 73;
    let z = small_product(small_product(alpha, alpha, n), (inverse(norm, n), 0), n);
    let t = small_product(z, z, n);
    assert_eq!(z, (15, 29));
    assert_eq!(t, (14, 29));
    assert_eq!(small_product(small_product(t, t, n), t, n), ROOTS[0]);
    let divisors = ROOTS.map(|r| coefficient_gcd(n, t, r));
    assert_eq!(divisors, [1, 7, 5]);
    println!("N={n} z={z:?} z^2={t:?} cube-root comparisons={divisors:?}");
}

fn orientation(p: i128) -> i128 {
    match p % 3 {
        1 => 1,
        2 => -1,
        _ => panic!("not coprime to 3"),
    }
}

fn odd_part(n: i128) -> i128 {
    n >> n.trailing_zeros()
}

fn main() {
    toy();
    let mut lines = io::stdin().lock().lines();
    assert_eq!(
        lines.next().unwrap().unwrap(),
        "seed\tid\tbits\tn_hex\tp_hex\tq_hex"
    );
    let (mut inputs, mut only_three, mut scalar_one, mut mixed) = (0, 0, 0, 0);
    for line in lines {
        let line = line.unwrap();
        let cols: Vec<_> = line.split('\t').collect();
        let hex = |i: usize| i128::from_str_radix(cols[i], 16).unwrap();
        let (n, p, q) = (hex(3), hex(4), hex(5));
        assert!(p != q && p * q == n && n < 1_i128 << 105);
        let (sigma, tau) = (orientation(p), orientation(q));
        let g = odd_part(gcd(p - sigma, q - tau));
        let e = odd_part(n - orientation(n));
        assert_eq!(sigma * tau, orientation(n));
        assert_eq!(gcd(e, p - sigma), g);
        assert_eq!(gcd(e, q - tau), g);
        assert_eq!(g % 3, 0);
        only_three += usize::from(g == 3);
        scalar_one += usize::from(odd_part(gcd(p - 1, q - 1)) == 1);

        // Ground truth only: glue the nine known local root pairs by CRT.
        // The ring-coefficient comparison itself receives just n and the candidate.
        let v = p * inverse(p, q);
        let crt = |a: i128, b: i128| (a + (b - a) * v).rem_euclid(n);
        for (i, a) in ROOTS.iter().enumerate() {
            for (j, b) in ROOTS.iter().enumerate() {
                let t = (crt(a.0, b.0), crt(a.1, b.1));
                for (k, &root) in ROOTS.iter().enumerate() {
                    let expected = match (k == i, k == j) {
                        (true, true) => n,
                        (true, false) => p,
                        (false, true) => q,
                        (false, false) => 1,
                    };
                    assert_eq!(coefficient_gcd(n, t, root), expected);
                }
                mixed += usize::from(i != j);
            }
        }
        inputs += 1;
    }
    println!(
        "panel={inputs} scalar_g=1:{scalar_one} torus_g=3:{only_three} torus_g>3:{}",
        inputs - only_three
    );
    println!("oracle-supplied mixed cubic roots with both factors recovered: {mixed}");
}
