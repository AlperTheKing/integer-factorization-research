// Exact complete toy twin enumeration; no factors are supplied to the sampler.
use std::collections::BTreeSet;
#[path = "twin_lattice.rs"]
mod lattice;
use lattice::*;

struct Enumeration {
    points: BTreeSet<Q>,
    u: Q,
    v: Q,
    known: Int,
    slices: usize,
    projected_pairs: usize,
}

fn enumerate(alpha: Q) -> Enumeration {
    let n = dot(alpha, alpha);
    let (bez, bs) = kernel(alpha);
    let [u, v, w] = reduce(bs, n);
    let a = dot(u, u);
    let b = dot(u, v);
    let c = dot(v, v);
    let d = dot(u, w);
    let e = dot(v, w);
    let f = dot(w, w);
    let h = a * c - b * b;
    assert_eq!(
        a * c * f + 2 * b * d * e - a * e * e - c * d * d - f * b * b,
        n
    );
    let delta = combine(mul(conjugate(u), v), 1, [1, 0, 0, 0], -b);
    let ad = mul(alpha, delta);
    let known = dot(bez, ad).rem_euclid(n);
    assert!(combine(ad, 1, alpha, -known)
        .into_iter()
        .all(|x| x % n == 0));
    assert_eq!((known * known + h) % n, 0);
    let mut points = BTreeSet::new();
    let (slices, projected_pairs) = visit_shell([u, v, w], n, |point| {
        assert_eq!((dot(point, alpha), dot(point, point)), (0, n));
        assert!(points.insert(point), "duplicate twin callback");
        false
    });
    Enumeration {
        points,
        u,
        v,
        known,
        slices,
        projected_pairs,
    }
}

fn sphere(n: Int) -> Vec<Q> {
    let mut points = Vec::new();
    let r = n.isqrt();
    for a in -r..=r {
        let s = (n - a * a).isqrt();
        for b in -s..=s {
            let t = (n - a * a - b * b).isqrt();
            for c in -t..=t {
                let k = n - a * a - b * b - c * c;
                let d = k.isqrt();
                if d * d == k {
                    points.push([a, b, c, d]);
                    if d != 0 {
                        points.push([a, b, c, -d]);
                    }
                }
            }
        }
    }
    points
}

fn main() {
    let norms = [
        15, 21, 33, 35, 39, 51, 55, 57, 65, 69, 77, 85, 91, 95, 119, 143, 187, 221, 299, 391,
    ];
    let mut totals = [0usize; 7];
    let mut witnesses = 0;
    for n in norms {
        let ambient = sphere(n);
        for &alpha in &ambient {
            if alpha[0] < 0 || !alpha.windows(2).all(|ab| ab[0] <= ab[1]) {
                continue;
            }
            let en = enumerate(alpha);
            totals[0] += 1;
            totals[1] += en.slices;
            totals[2] += en.projected_pairs;
            let reference = ambient
                .iter()
                .copied()
                .filter(|&v| dot(v, alpha) == 0)
                .collect();
            assert_eq!(en.points, reference);
            totals[3] += en.points.len();
            let trivial: BTreeSet<_> = (1..4)
                .flat_map(|j| {
                    [-1, 1].into_iter().flat_map(move |s| {
                        let mut e = [0; 4];
                        e[j] = s;
                        [mul(alpha, e), mul(e, alpha)]
                    })
                })
                .collect();
            let a = dot(en.u, en.u);
            let b = dot(en.u, en.v);
            let h = a * dot(en.v, en.v) - b * b;
            if bezout(a * h, n).0 != 1 {
                continue;
            }
            totals[4] += 1;
            for beta in en.points {
                let x = dot(beta, en.u);
                let y = dot(beta, en.v);
                let (g, inv, _) = bezout(x, n);
                let mixed = !trivial.contains(&beta);
                if g != 1 {
                    assert!(!mixed);
                    continue;
                }
                let root = ((a * y - b * x) * inv).rem_euclid(n);
                assert_eq!((root * root + h) % n, 0);
                let is_new = root != en.known && (root + en.known) % n != 0;
                assert_eq!(is_new, mixed);
                totals[5] += 1;
                if mixed {
                    let divisor = bezout(root - en.known, n).0;
                    assert!(divisor > 1 && divisor < n && n % divisor == 0);
                    totals[6] += 1;
                }
            }
            witnesses += 1;
        }
    }
    assert!(witnesses > 0 && totals[6] > 0);
    println!("norms={} canonical inputs={} slices={} projected coefficient pairs={} ambient-matched twins={}",norms.len(),totals[0],totals[1],totals[2],totals[3]);
    println!(
        "regular planes={} invertible roots checked={} mixed roots with proper gcd={}",
        totals[4], totals[5], totals[6]
    );
}
