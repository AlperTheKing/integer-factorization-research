type Affine = Option<(u64, u64)>;
fn fpow(mut x: u64, mut e: u64, p: u64) -> u64 {
    let mut t = 1;
    while e > 0 {
        if e % 2 != 0 {
            t = t * x % p;
        }
        x = x * x % p;
        e /= 2;
    }
    t
}
fn add_ref(p: u64, a: u64, u: Affine, v: Affine) -> Affine {
    let (Some((x, y)), Some((s, t))) = (u, v) else {
        return u.or(v);
    };
    if x == s && (y + t) % p == 0 {
        return None;
    }
    let (num, den) = if x == s {
        ((3 * x * x + a) % p, 2 * y % p)
    } else {
        ((t + p - y) % p, (s + p - x) % p)
    };
    let slope = num * fpow(den, p - 2, p) % p;
    let z = (slope * slope + 2 * p - x - s) % p;
    Some((z, (slope * ((x + p - z) % p) + p - y) % p))
}
fn mul_ref(p: u64, a: u64, mut u: Affine, mut k: u64) -> Affine {
    let mut result = None;
    while k > 0 {
        if k % 2 != 0 {
            result = add_ref(p, a, result, u);
        }
        u = add_ref(p, a, u, u);
        k /= 2;
    }
    result
}
fn decoded(m: Montgomery, u: Jacob) -> Affine {
    if u.z == 0 {
        return None;
    }
    let zi = fpow(m.mul(u.z, 1), m.n - 2, m.n);
    Some((
        m.mul(u.x, 1) * fpow(zi, 2, m.n) % m.n,
        m.mul(u.y, 1) * fpow(zi, 3, m.n) % m.n,
    ))
}
fn check_family<const CM: bool>() -> usize {
    let mut checks = 0;
    for p in (5..=127).filter(|&p| prime(p)) {
        let m = Montgomery::new(p);
        for slot in 0..8 {
            let mut state = seed(p, slot);
            let (q, a, b) = sample::<CM>(m, &mut state);
            let (av, bv) = (m.mul(a, 1), m.mul(b, 1));
            let (x, y) = decoded(m, q).unwrap();
            assert_eq!((x * x * x + av * x + bv) % p, y * y % p);
            assert_eq!(
                discriminant::<CM>(m, a, b) == 0,
                (4 * av * av * av + 27 * bv * bv) % p == 0
            );
            if discriminant::<CM>(m, a, b) == 0 {
                continue;
            }
            let mut curve = MarkedCurve::<CM> {
                m,
                a,
                exceptional: Signals::new(m),
            };
            let mut pnt = q;
            let mut expected = Some((x, y));
            for e in B1_POWERS {
                pnt = curve.times(pnt, e);
                expected = mul_ref(p, av, expected, e);
                assert_eq!(decoded(m, pnt), expected);
                checks += 1;
            }
            for k in [1, 2, 3, 7, 11, 13, 30, 60, 90, 600] {
                assert_eq!(
                    decoded(m, curve.times(q, k)),
                    mul_ref(p, av, Some((x, y)), k)
                );
                checks += 1;
            }
        }
    }
    checks
}
fn validate() {
    let a = check_family::<true>();
    let b = check_family::<false>();
    assert!(a > 5000 && b > 5000);
    println!("{a} CM and {b} general affine group/scalar checks passed; each nonsingular sampled point verified.");
}
