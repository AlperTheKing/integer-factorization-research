type Affine = Option<(u64, u64)>;
fn powmod(mut x: u64, mut k: u64, p: u64) -> u64 {
    let mut t = 1;
    while k > 0 {
        if k & 1 != 0 {
            t = t * x % p;
        }
        x = x * x % p;
        k >>= 1;
    }
    t
}
fn affine_plus(p: u64, a: Affine, b: Affine) -> Affine {
    let (Some((x, y)), Some((v, w))) = (a, b) else {
        return a.or(b);
    };
    if x == v && (y + w) % p == 0 {
        return None;
    }
    let (num, den) = if x == v {
        (3 * x * x % p, 2 * y % p)
    } else {
        ((w + p - y) % p, (v + p - x) % p)
    };
    let s = num * powmod(den, p - 2, p) % p;
    let z = (s * s + 2 * p - x - v) % p;
    Some((z, (s * ((x + p - z) % p) + p - y) % p))
}
fn affine_times(p: u64, mut a: Affine, mut k: u64) -> Affine {
    let mut r = None;
    while k > 0 {
        if k & 1 != 0 {
            r = affine_plus(p, r, a);
        }
        a = affine_plus(p, a, a);
        k >>= 1;
    }
    r
}
fn normalized(m: Montgomery, v: Jacob, p: u64) -> Affine {
    let dec = |v| m.mul(v, 1) % p;
    let z = dec(v.z);
    if z == 0 {
        return None;
    }
    let iz = powmod(z, p - 2, p);
    Some((dec(v.x) * iz.pow(2) % p, dec(v.y) * iz.pow(3) % p))
}
fn checks() {
    let mut points = 0;
    for p in (5..=257).filter(|&p| prime(p)) {
        let mut ec = Curve::new(p);
        let initial = ec.start();
        let mut stage = initial;
        let base = Some((3 % p, 5 % p));
        let mut reduced = base;
        for e in B1_POWERS {
            stage = ec.times(stage, e);
            reduced = affine_times(p, reduced, e);
            assert_eq!(normalized(ec.m, stage, p), reduced);
        }
        for (start, a) in [(initial, base), (stage, reduced)] {
            for cubed in [false, true] {
                let k = |j: u64| if cubed { j.pow(3) } else { j };
                let mut ks = Vec::new();
                for j in BABIES {
                    ks.push((k(j), ec.times(start, k(j))));
                }
                ks.extend(
                    ec.giant_table(start, cubed)
                        .into_iter()
                        .enumerate()
                        .map(|(i, r)| (k(30 * (i as u64 + 1)), r)),
                );
                for (index, r) in ks {
                    let expected = affine_times(p, a, index);
                    assert_eq!(normalized(ec.m, r, p), expected);
                    for cube_x in [false, true] {
                        let (x, z) = ec.coordinate(r, cube_x);
                        let (x, z) = (ec.m.mul(x, 1), ec.m.mul(z, 1));
                        assert_eq!(
                            (z != 0).then(|| x * powmod(z, p - 2, p) % p),
                            expected.map(|(v, _)| if cube_x { v.pow(3) % p } else { v })
                        );
                    }
                    points += 1;
                }
            }
        }
    }
    let mut ec = Curve::new(101 * 103);
    let (m, p, q) = (ec.m, 101, 103);
    let crt = |a: u64, b: u64| (0..q).map(|k| a + p * k).find(|v| v % q == b).unwrap();
    let lift = |a: (u64, u64), b: (u64, u64)| Jacob {
        x: m.encode(crt(a.0, b.0)),
        y: m.encode(crt(a.1, b.1)),
        z: m.one,
    };
    let base = Some((3, 5));
    let mut checked = 0;
    let mut separated = 0;
    for i in 1..=15 {
        for j in 1..=15 {
            let (ap, aq) = (affine_times(p, base, i), affine_times(q, base, j));
            let (Some(a), Some(b)) = (ap, aq) else {
                continue;
            };
            let result = ec.plus(ec.start(), lift(a, b));
            if let Some(d) = ec.exceptional.take(m) {
                assert!(d == p || d == q);
                separated += 1;
            } else {
                assert_eq!(normalized(m, result, p), affine_plus(p, base, ap));
                assert_eq!(normalized(m, result, q), affine_plus(q, base, aq));
            }
            checked += 1;
        }
    }
    let anti = lift((3, p - 5), (3, 5));
    let _ = ec.plus(ec.start(), anti);
    assert_eq!(ec.exceptional.take(m), Some(q));
    let root = (0..p).find(|r| r * r * r % p == 2).unwrap();
    let _ = ec.double(lift((root, 0), (3, 5)));
    assert_eq!(ec.exceptional.take(m), Some(p));
    for term in [0, p, q] {
        ec.exceptional.record(m, m.encode(term));
    }
    assert!(matches!(ec.exceptional.take(m), Some(101 | 103)));
    ec.exceptional.record(m, 0);
    assert_eq!(ec.exceptional.take(m), None);
    assert!(separated > 0);
    println!("{points} linear/cubic indexed field points and their x and x³ coordinates matched; {checked} CRT composite additions, {separated} separated; opposite/tangent mixture, partial y=0, full-product recovery and zero-only cases passed");
}

fn witnesses() {
    println!("n\tr\ti\tj\tx_i\tx_j\tx_i_over_x_j_mod_r");
    for (n, r) in [
        (144657830176393u64, 16218331u64),
        (146450509148347, 15707569),
    ] {
        assert!(prime(r) && n % r == 0);
        let q = B1_POWERS
            .into_iter()
            .fold(Some((3, 5)), |pt, e| affine_times(r, pt, e));
        let mut found = 0;
        for k in 1..=20 {
            for j in BABIES {
                let i = 30 * k;
                let (Some((x, _)), Some((y, _))) = (affine_times(r, q, i), affine_times(r, q, j))
                else {
                    continue;
                };
                if x != y && powmod(x, 3, r) == powmod(y, 3, r) {
                    let omega = x * powmod(y, r - 2, r) % r;
                    assert!(omega != 1 && powmod(omega, 3, r) == 1);
                    println!("{n}\t{r}\t{i}\t{j}\t{x}\t{y}\t{omega}");
                    found += 1;
                }
            }
        }
        assert_eq!(found, 1);
    }
}
