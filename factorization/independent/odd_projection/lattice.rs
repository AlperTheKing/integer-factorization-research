// Exact retrospective diagnostic for the published 72--104-bit panel.
// rustc --edition=2021 -C overflow-checks=on lattice.rs -o /tmp/odd-lattice
use std::io::{self, BufRead};

type Point = (i128, i128);

fn gcd(mut a: i128, mut b: i128) -> i128 {
    a = a.abs();
    b = b.abs();
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn pow_mod(mut a: i128, mut k: i128, n: i128) -> i128 {
    // Used only in the known local fields; p and q each fit in 54 bits.
    let mut v = 1;
    while k > 0 {
        if k % 2 == 1 {
            v = v * a % n;
        }
        a = a * a % n;
        k /= 2;
    }
    v
}

fn ceil_div(a: i128, positive_b: i128) -> i128 {
    -(-a).div_euclid(positive_b)
}

fn height((a, b): Point) -> i128 {
    a.abs().max(b.abs())
}

fn canonical((a, b): Point) -> Point {
    if b < 0 {
        (-a, -b)
    } else {
        (a, b)
    }
}

pub(crate) fn basis_at_sqrt(n: i128, z: i128) -> (Point, Point) {
    let (mut u, mut v) = ((n, 0), (z, 1));
    while v.0 > n / v.0 {
        let k = u.0 / v.0;
        (u, v) = (v, (u.0 % v.0, u.1 - k * v.1));
    }
    assert!(v.0 > 0 && v.1 != 0);
    assert_eq!((u.0 * v.1 - u.1 * v.0).abs(), n);
    (v, u)
}

fn shortest(n: i128, z: i128) -> Point {
    let (s, t) = basis_at_sqrt(n, z);
    // At most one of t+k*s, k=-1,0,1, is nonprimitive for each p|N.
    let mut best = [s, t, (t.0 + s.0, t.1 + s.1), (t.0 - s.0, t.1 - s.1)]
        .into_iter()
        .filter(|&(a, b)| gcd(a, b) == 1)
        .map(canonical)
        .min_by_key(|&v| (height(v), v))
        .unwrap();
    let h = height(best);
    let j_max = h * (s.0.abs() + s.1.abs()) / n;
    for j in -j_max..=j_max {
        let (ax, ay) = (j * t.0, j * t.1);
        let mut lo = ceil_div(-h - ax, s.0);
        let mut hi = (h - ax).div_euclid(s.0);
        let sy = s.1.abs();
        let cy = ay * s.1.signum();
        lo = lo.max(ceil_div(-h - cy, sy));
        hi = hi.min((h - cy).div_euclid(sy));
        for i in lo..=hi {
            let v = canonical((i * s.0 + ax, i * s.1 + ay));
            if gcd(v.0, v.1) == 1 && (height(v), v) < (height(best), best) {
                best = v;
            }
        }
    }
    best
}

fn roots_of_order(p: i128, d: i128) -> Vec<i128> {
    let primitive: Vec<_> = (1..d).filter(|&i| gcd(i, d) == 1).collect();
    let primes: Vec<_> = (2..=d)
        .filter(|&f| d % f == 0 && (2..f).all(|e| f % e != 0))
        .collect();
    let root = (2..p)
        .map(|v| pow_mod(v, (p - 1) / d, p))
        .find(|&v| primes.iter().all(|&f| pow_mod(v, d / f, p) != 1))
        .unwrap();
    primitive.iter().map(|&i| pow_mod(root, i, p)).collect()
}

fn main() {
    let roots = std::env::args().any(|arg| arg == "--roots");
    let all_orders = std::env::args().any(|arg| arg == "--all-orders");
    let mut rows = io::stdin().lock().lines();
    assert_eq!(
        rows.next().unwrap().unwrap(),
        "seed\tid\tbits\tn_hex\tp_hex\tq_hex"
    );
    if roots {
        println!("seed\tid\tbits\tn_hex\torder_p\torder_q\tz\theight\ta\tb");
    } else {
        println!(
            "seed\tid\tbits\tn_hex\todd_gcd\troot_count\tmin_height\torder_p\torder_q\tz\ta\tb"
        );
    }
    for line in rows {
        let line = line.unwrap();
        let f: Vec<_> = line.split('\t').collect();
        let parse = |i: usize| i128::from_str_radix(f[i], 16).unwrap();
        let (n, p, q) = (parse(3), parse(4), parse(5));
        assert_eq!(p * q, n);
        assert!(p != q && p > 2 && q > 2 && p < 1 << 54 && q < 1 << 54);
        let mut g = gcd(p - 1, q - 1);
        g >>= g.trailing_zeros();
        let prefix = f[..4].join("\t");
        let inv_p = pow_mod(p % q, q - 2, q);
        let mut best = None;
        let mut count = 0;
        let local_roots = |prime| {
            let mut items = vec![(1, 1)];
            for d in (3..=g).step_by(2).filter(|v| g % v == 0) {
                items.extend(roots_of_order(prime, d).into_iter().map(|root| (d, root)));
            }
            assert_eq!(items.len() as i128, g);
            items
        };
        let xs = local_roots(p);
        let ys = local_roots(q);
        for &(dp, x) in &xs {
            for &(dq, y) in &ys {
                if (dp == 1 && dq == 1) || (!all_orders && dp != dq) {
                    continue;
                }
                let z = x + p * ((y - x) * inv_p).rem_euclid(q);
                let (a, b) = shortest(n, z);
                assert!(b > 0 && gcd(a, b) == 1 && gcd(b, n) == 1);
                assert_eq!((a - x * b).rem_euclid(p), 0);
                assert_eq!((a - y * b).rem_euclid(q), 0);
                let h = height((a, b));
                count += 1;
                let candidate = (h, dp, dq, z, a, b);
                if best.is_none_or(|prior| candidate < prior) {
                    best = Some(candidate);
                }
                if roots {
                    println!("{prefix}\t{dp}\t{dq}\t{z}\t{h}\t{a}\t{b}");
                }
            }
        }
        if !roots {
            match best {
                Some((h, dp, dq, z, a, b)) => {
                    println!("{prefix}\t{g}\t{count}\t{h}\t{dp}\t{dq}\t{z}\t{a}\t{b}")
                }
                None => println!("{prefix}\t{g}\t0\t-\t-\t-\t-\t-\t-"),
            }
        }
    }
}
