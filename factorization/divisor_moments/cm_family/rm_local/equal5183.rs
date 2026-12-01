mod local {
    #![allow(dead_code)]
    include!("check.rs");

    pub fn verify(p: i64, s: i64, t: i64) -> (i64, i64, i64, i64, i64, i64, i64) {
        let f = Field::new(p);
        let den = f.red(s * s - 2);
        let inv = (1..p).find(|&u| f.red(u * den) == 1).unwrap();
        let v = f.red((s * s + 2) * inv);
        let c = f.red(v * v * t - 1);
        let v4 = f.red(f.red(v * v).pow(2));
        for value in [
            2 * v,
            v * v - 1,
            v * v + 1,
            c,
            t * t - 4 * c,
            v4 - t * v * v + c,
            1 - t * v * v + c * v4,
        ] {
            assert_ne!(f.red(value), 0);
        }
        let value = |x| {
            let xx = f.mul(x, x);
            let quartic = f.add(f.add(f.mul(xx, xx), f.scale(-t, xx)), (c, 0));
            f.mul(
                f.mul(f.add(f.scale(v, x), (-1, 0)), f.add(x, (-v, 0))),
                quartic,
            )
        };
        let mut squares = vec![0i64; (p * p) as usize];
        for u in 0..p {
            for w in 0..p {
                let (a, b) = f.mul((u, w), (u, w));
                squares[(a * p + b) as usize] += 1;
            }
        }
        let cp = f.roots[v as usize]
            + (0..p)
                .map(|u| f.roots[value((u, 0)).0 as usize])
                .sum::<i64>();
        let mut cp2 = 2;
        for u in 0..p {
            for w in 0..p {
                let (a, b) = value((u, w));
                let fiber = squares[(a * p + b) as usize];
                assert_eq!(fiber, f.roots[f.red(a * a - f.nonsquare * b * b) as usize]);
                cp2 += fiber;
            }
        }
        let jac = (cp * cp + cp2) / 2 - p;
        assert_eq!((p + 1 - cp) % 2, 0);
        let a = (p + 1 - cp) / 2;
        let k = p + 1 - a;
        let b = (1..p).find(|b| 2 * b * b == k * k - jac).unwrap();
        let h = 71 * 73;
        assert_eq!(jac % h, 0);
        assert_ne!((jac / h) % 71, 0);
        assert_ne!((jac / h) % 73, 0);
        let root = (0..h).find(|r| (b * r - k).rem_euclid(h) == 0).unwrap();
        assert_eq!(root * root % h, 2);
        (v, cp, cp2, jac, a, b, root.min(h - root))
    }
}
fn main() {
    let h: i64 = 5183;
    for (p, s, t, expected) in [
        (257, 6, 21, (243, 282, 66114, 72562, -12, 13, 1574)),
        (487, 25, 99, (44, 492, 235746, 238418, -2, 29, 698)),
    ] {
        let row = local::verify(p, s, t);
        assert_eq!(row, expected);
        for (i, j, hit) in [(79, 23, p == 257), (89, 37, p == 487)] {
            assert_ne!((i - j) % h, 0);
            assert_ne!((i + j) % h, 0);
            assert_eq!((i - j * row.6) % h == 0 || (i + j * row.6) % h == 0, hit);
        }
        println!("p={p} s={s} t={t} (v,C1,C2,J,a,abs(b),root_up_to_sign)={row:?}");
    }
}
