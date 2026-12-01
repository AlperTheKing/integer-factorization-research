#[allow(dead_code)]
mod local {
    include!("../rm_equal/check.rs");
    pub fn reference(
        p: u64,
        s: u64,
        t: u64,
        x: u64,
        y: u64,
        count: usize,
    ) -> Vec<(Vec<u64>, Vec<u64>)> {
        let c = Curve::new(p as i64, s as i64, t as i64);
        let x = x as i64;
        let y = y as i64;
        let u = c.inv(x - c.v);
        let w = c.red(y * c.red(u.pow(3)));
        let convert = |(q, r): (Vec<i64>, Vec<i64>)| {
            (
                q.into_iter().map(|x| x as u64).collect(),
                r.into_iter().map(|x| x as u64).collect(),
            )
        };
        let mut out = vec![convert(c.image(x, y).unwrap())];
        let mut d = (vec![1], vec![]);
        for _ in 1..=count {
            d = c.plus_point(&d, u, w);
            out.push(convert(d.clone()));
        }
        out
    }
}
#[allow(dead_code)]
mod examined {
    include!("solver.rs");
    pub fn check() {
        let mut cnt = 0;
        for (p, s, t) in [(13, 3, 7), (19, 1, 4), (257, 6, 21), (487, 25, 99)] {
            let mut found = 0;
            'search: for x in 0..p {
                for y in 1..p {
                    let Ok((curve, point)) = Curve::from_mark(p, s, x, y) else {
                        continue;
                    };
                    if curve.t != t || curve.image(x, y).is_err() {
                        continue;
                    }
                    let reference = super::local::reference(p, s, t, x, y, 37);
                    assert_eq!(curve.image(x, y).unwrap(), reference[0]);
                    for k in 1..=37 {
                        assert_eq!(curve.times(&point, k).unwrap(), reference[k as usize]);
                    }
                    for (a, b) in [(1, 2), (2, 9), (4, 13), (13, 17), (10, 10), (12, 23)] {
                        assert_eq!(
                            curve.compose(&reference[a], &reference[b]).unwrap(),
                            reference[a + b]
                        );
                    }
                    cnt += 44;
                    found += 1;
                    if found == 3 {
                        break 'search;
                    }
                }
            }
            assert_eq!(found, 3);
        }
        let mut cls = Vec::new();
        for p in [257, 487] {
            let (s, x, y) = (74536 % p, 89166 % p, 29926 % p);
            let (c, point) = Curve::from_mark(p, s, x, y).unwrap();
            let q = c.times(&point, M).unwrap();
            let a = c.times(&q, 79).unwrap();
            let b = c.times(&c.image(x, y).unwrap(), 23 * M).unwrap();
            assert_eq!(a.0[0], 119418 % p);
            assert_eq!(b.0[0], 25356 % p);
            cls.push((p, a.0 == b.0));
        }
        assert_eq!(cls, [(257, true), (487, false)]);
        let (cc, base) = Curve::from_mark(125159, 74536, 89166, 29926).unwrap();
        let mut acc = base.clone();
        let mut prefix = 1u128;
        'chain: for bit in (0..M.ilog2()).rev() {
            let next = cc.compose(&acc, &acc);
            match next {
                Ok(value) => acc = value,
                Err(d) => {
                    println!("Public replay first nonunit gcd {d} at bit {bit}, doubling prefix {prefix}.");
                    break 'chain;
                }
            }
            prefix *= 2;
            if M & (1u128 << bit) != 0 {
                match cc.compose(&acc, &base) {
                    Ok(value) => acc = value,
                    Err(d) => {
                        println!("Public replay first nonunit gcd {d} at bit {bit}, adding P to prefix {prefix}.");
                        break 'chain;
                    }
                }
                prefix += 1;
            }
        }
        let replay = replay();
        assert!(matches!(replay.0, Some(257) | Some(487)));
        let ordinary = match run_mark(125159, 74536, 89166, 29926, false) {
            Attempt::Hit(d, tag) => (Some(d), tag),
            Attempt::Stop(tag) => (None, tag),
            Attempt::Retry => (None, "unusable"),
        };
        println!("Independent field comparisons: {cnt}. Paired equality {cls:?}.");
        println!("Whole N=125159: RM {replay:?}, scalar {ordinary:?}.");
    }
}
fn main() {
    examined::check();
}
