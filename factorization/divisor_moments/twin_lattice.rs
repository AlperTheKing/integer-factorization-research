pub(crate) type Int = i128;
pub(crate) type Q = [Int; 4];

pub(crate) fn dot(x: Q, y: Q) -> Int {
    x.iter().zip(y).map(|(a, b)| a * b).sum()
}
pub(crate) fn combine(x: Q, a: Int, y: Q, b: Int) -> Q {
    std::array::from_fn(|i| a * x[i] + b * y[i])
}
pub(crate) fn mul([a, b, c, d]: Q, [e, f, g, h]: Q) -> Q {
    [
        a * e - b * f - c * g - d * h,
        a * f + b * e + c * h - d * g,
        a * g - b * h + c * e + d * f,
        a * h + b * g - c * f + d * e,
    ]
}
pub(crate) fn conjugate([a, b, c, d]: Q) -> Q {
    [a, -b, -c, -d]
}
pub(crate) fn bezout(a: Int, b: Int) -> (Int, Int, Int) {
    if b == 0 {
        return (a.abs(), a.signum(), 0);
    }
    let (g, r, s) = bezout(b, a.rem_euclid(b));
    (g, s, r - a.div_euclid(b) * s)
}
pub(crate) fn ceil_div(a: Int, b: Int) -> Int {
    -(-a).div_euclid(b)
}
fn nearest(a: Int, b: Int) -> Int {
    (a + b / 2).div_euclid(b)
}

pub(crate) fn kernel(alpha: Q) -> (Q, [Q; 3]) {
    let mut cols: [Q; 4] = std::array::from_fn(|j| std::array::from_fn(|i| Int::from(i == j)));
    for j in 1..4 {
        let a = dot(alpha, cols[0]);
        let b = dot(alpha, cols[j]);
        let (g, r, s) = bezout(a, b);
        if g == 0 {
            continue;
        }
        let old = cols[0];
        cols[0] = combine(old, r, cols[j], s);
        cols[j] = combine(old, -b / g, cols[j], a / g);
    }
    assert_eq!(dot(alpha, cols[0]), 1);
    (cols[0], [cols[1], cols[2], cols[3]])
}

pub(crate) fn reduce(mut bs: [Q; 3], n: Int) -> [Q; 3] {
    let mut k = 1;
    while k < 3 {
        for j in (0..k).rev() {
            let a = dot(bs[0], bs[0]);
            let (num, den) = if j == 0 {
                (dot(bs[k], bs[0]), a)
            } else {
                let b = dot(bs[0], bs[1]);
                (
                    a * dot(bs[k], bs[1]) - b * dot(bs[k], bs[0]),
                    a * dot(bs[1], bs[1]) - b * b,
                )
            };
            let mu = nearest(num, den);
            bs[k] = combine(bs[k], 1, bs[j], -mu);
        }
        let a = dot(bs[0], bs[0]);
        let b = dot(bs[0], bs[1]);
        let h = a * dot(bs[1], bs[1]) - b * b;
        let w = a * dot(bs[1], bs[2]) - b * dot(bs[0], bs[2]);
        let lovasz = if k == 1 {
            4 * dot(bs[1], bs[1]) >= 3 * a
        } else {
            4 * (n * a + w * w) >= 3 * h * h
        };
        if lovasz {
            k += 1;
        } else {
            bs.swap(k, k - 1);
            k = 1;
        }
    }
    bs
}

/// Enumerate the shell; the visitor returns true to stop early.
pub(crate) fn visit_shell(bs: [Q; 3], n: Int, mut visit: impl FnMut(Q) -> bool) -> (usize, usize) {
    let [u, v, w] = bs;
    let a = dot(u, u);
    let b = dot(u, v);
    let c = dot(v, v);
    let d = dot(u, w);
    let e = dot(v, w);
    let f = dot(w, w);
    let h = a * c - b * b;
    let k = a * e - b * d;
    let (mut projected_pairs, mut slices) = (0, 0);
    for z in -h.isqrt()..=h.isqrt() {
        slices += 1;
        let radius = (a * n * (h - z * z)).isqrt();
        for t in ceil_div(-radius - k * z, h)..=(radius - k * z).div_euclid(h) {
            projected_pairs += 1;
            let rt = b * t + d * z;
            let constant = c * t * t + 2 * e * t * z + f * z * z - n;
            let disc = rt * rt - a * constant;
            if disc < 0 || disc.isqrt().pow(2) != disc {
                continue;
            }
            let q = disc.isqrt();
            let roots = [-rt + q, -rt - q];
            let count = if q == 0 { 1 } else { 2 };
            for &numerator in &roots[..count] {
                if numerator % a != 0 {
                    continue;
                }
                let point = combine(combine(u, numerator / a, v, t), 1, w, z);
                if visit(point) {
                    return (slices, projected_pairs);
                }
            }
        }
    }
    (slices, projected_pairs)
}
