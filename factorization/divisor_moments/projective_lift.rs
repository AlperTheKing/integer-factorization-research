//! Exact small-input oracle for prescribing the kernel of a norm-N quaternion.
//! The lift only receives N, its split-algebra chart, and a primitive line.

use std::collections::{BTreeMap, BTreeSet};

type Z = i128;
type Coeff = [Z; 4];
type Line = (Z, Z);

fn dot(a: Coeff, b: Coeff) -> Z {
    a.into_iter().zip(b).map(|(x, y)| x * y).sum()
}

fn conjugate([a, b, c, d]: Coeff) -> Coeff {
    [a, -b, -c, -d]
}

fn multiply([a, b, c, d]: Coeff, [w, x, y, z]: Coeff) -> Coeff {
    [
        a * w - b * x - c * y - d * z,
        a * x + b * w + c * z - d * y,
        a * y - b * z + c * w + d * x,
        a * z + b * y - c * x + d * w,
    ]
}

fn gcd(mut a: Z, mut b: Z) -> Z {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a.abs()
}

fn inverse(a: Z, n: Z) -> Z {
    let (mut r, mut s) = (n, a.rem_euclid(n));
    let (mut u, mut v) = (0, 1);
    while s != 0 {
        let q = r / s;
        (r, s) = (s, r - q * s);
        (u, v) = (v, u - q * v);
    }
    assert_eq!(r, 1);
    u.rem_euclid(n)
}

// Hurwitz elements have four even or four odd doubled coordinates.
fn hurwitz_mul(a: Coeff, b: Coeff) -> Coeff {
    multiply(a, b).map(|v| {
        assert_eq!(v % 2, 0);
        v / 2
    })
}

fn hurwitz_norm(a: Coeff) -> Z {
    dot(a, a) / 4
}

fn nearest_quotient(a: Coeff, b: Coeff) -> Coeff {
    let den = hurwitz_norm(b);
    let num = hurwitz_mul(a, conjugate(b));
    let candidates =
        [0, 1].map(|parity| num.map(|v| parity + 2 * (v - parity * den + den).div_euclid(2 * den)));
    candidates
        .into_iter()
        .min_by_key(|candidate| {
            (0..4)
                .map(|i| (candidate[i] * den - num[i]).pow(2))
                .sum::<Z>()
        })
        .unwrap()
}

fn right_gcd(mut a: Coeff, mut b: Coeff) -> Coeff {
    while b != [0; 4] {
        let product = hurwitz_mul(nearest_quotient(a, b), b);
        let remainder = std::array::from_fn(|i| a[i] - product[i]);
        assert!(2 * hurwitz_norm(remainder) <= hurwitz_norm(b));
        (a, b) = (b, remainder);
    }
    a
}

fn hurwitz_units() -> Vec<Coeff> {
    let mut units = Vec::new();
    for j in 0..4 {
        for sign in [-2, 2] {
            let mut u = [0; 4];
            u[j] = sign;
            units.push(u);
        }
    }
    for mask in 0..16 {
        units.push(std::array::from_fn(|i| {
            if mask & (1 << i) != 0 {
                1
            } else {
                -1
            }
        }));
    }
    units
}

struct Chart {
    n: Z,
    s: Z,
    t: Z,
}

impl Chart {
    // T having a proper gcd already factors N. The independent oracle chooses
    // seeds from the shell with the demonstrated invertible coordinate pair.
    fn from_seed([a, b, c, d]: Coeff) -> Option<Self> {
        let n = a * a + b * b + c * c + d * d;
        let den = c * c + d * d;
        if gcd(den, n) != 1 {
            return None;
        }
        let recip = inverse(den, n);
        let s = ((a * c + b * d) * recip).rem_euclid(n);
        let t = ((b * c - a * d) * recip).rem_euclid(n);
        assert_eq!((s * s + t * t + 1) % n, 0);
        Some(Self { n, s, t })
    }

    fn matrix(&self, [a, b, c, d]: Coeff) -> Coeff {
        let (s, t) = (self.s, self.t);
        [
            a + s * c + t * d,
            b + t * c - s * d,
            -b + t * c - s * d,
            a - s * c - t * d,
        ]
        .map(|v| v.rem_euclid(self.n))
    }

    fn lift(&self, (x, y): Line, units: &[Coeff]) -> Coeff {
        let n = self.n;
        assert_eq!(gcd(gcd(x, y), n), 1);
        // Invert the quaternion chart on the matrix with first row (y, -x)
        // and second row zero. The unit (N+1)/2 represents one half modulo N.
        let half = (n + 1) / 2;
        let a = (half * y).rem_euclid(n);
        let b = (-half * x).rem_euclid(n);
        let lift =
            [a, b, -self.s * a - self.t * b, -self.t * a + self.s * b].map(|v| v.rem_euclid(n));
        assert_eq!(
            self.matrix(lift),
            [y.rem_euclid(n), (-x).rem_euclid(n), 0, 0]
        );
        let d = right_gcd([2 * n, 0, 0, 0], lift.map(|v| 2 * v));
        assert_eq!(hurwitz_norm(d), n);
        let a = units
            .iter()
            .map(|&u| hurwitz_mul(u, d))
            .find(|v| v.iter().all(|c| c % 2 == 0))
            .unwrap()
            .map(|v| v / 2);
        let [a0, a1, a2, a3] = self.matrix(a);
        assert_eq!((a0 * x + a1 * y).rem_euclid(n), 0);
        assert_eq!((a2 * x + a3 * y).rem_euclid(n), 0);
        a
    }
}

fn entire_shell(n: Z) -> BTreeSet<Coeff> {
    let max = n.isqrt();
    let mut shell = BTreeSet::new();
    for a in -max..=max {
        let bmax = (n - a * a).isqrt();
        for b in -bmax..=bmax {
            let cmax = (n - a * a - b * b).isqrt();
            for c in -cmax..=cmax {
                let rem = n - a * a - b * b - c * c;
                let d = rem.isqrt();
                if d * d == rem {
                    shell.insert([a, b, c, d]);
                    shell.insert([a, b, c, -d]);
                }
            }
        }
    }
    shell
}

// Known factors are used only by the independent labeling/counting oracle.
fn local_line((x, y): Line, r: Z) -> Z {
    assert!(x % r != 0 || y % r != 0);
    if y % r == 0 {
        r
    } else {
        (x * inverse(y, r)).rem_euclid(r)
    }
}

fn mixed_fibers(shell: &BTreeSet<Coeff>, chart: &Chart, p: Z, q: Z) -> usize {
    let mut fibers: BTreeMap<(Z, Z), Vec<Coeff>> = BTreeMap::new();
    for &a in shell {
        let [a0, a1, a2, a3] = chart.matrix(a);
        let kernel = if a0 % p != 0 || a1 % p != 0 {
            (-a1, a0)
        } else {
            (-a3, a2)
        };
        let image = if a0 % q != 0 || a2 % q != 0 {
            (a0, a2)
        } else {
            (a1, a3)
        };
        fibers
            .entry((local_line(kernel, p), local_line(image, q)))
            .or_default()
            .push(a);
    }
    assert_eq!(fibers.len() as Z, (p + 1) * (q + 1));
    for fiber in fibers.values() {
        assert_eq!(fiber.len(), 8);
        for &a in fiber {
            assert!(fiber.contains(&a.map(|v| -v)));
            assert_eq!(fiber.iter().filter(|&&b| dot(a, b) == 0).count(), 6);
        }
    }
    fibers.len()
}

fn verify(p: Z, q: Z) -> (usize, usize, usize, usize) {
    let n = p * q;
    let shell = entire_shell(n);
    let chart = shell.iter().find_map(|&a| Chart::from_seed(a)).unwrap();
    let mixed = mixed_fibers(&shell, &chart, p, q);
    assert_eq!(mixed, mixed_fibers(&shell, &chart, q, p));
    let units = hurwitz_units();
    let mut classes = BTreeMap::new();
    let mut reached = BTreeSet::new();
    let mut primitive_pairs = 0;
    for x in 0..n {
        for y in 0..n {
            if gcd(gcd(x, y), n) != 1 {
                continue;
            }
            primitive_pairs += 1;
            let a = chart.lift((x, y), &units);
            let key = (local_line((x, y), p), local_line((x, y), q));
            let entry = classes.entry(key).or_insert(((x, y), a, 0));
            entry.2 += 1;
            for &u in &units[..8] {
                let unit = u.map(|v| v / 2);
                reached.insert(multiply(unit, a));
            }
        }
    }
    assert_eq!(reached, shell);
    assert_eq!(classes.len() as Z, (p + 1) * (q + 1));
    let mut checks = 0;
    let mut useful = 0;
    for &((x, y), a, count) in classes.values() {
        assert_eq!(count, (p - 1) * (q - 1));
        for &((w, z), b, _) in classes.values() {
            let content = multiply(b, conjugate(a)).into_iter().fold(n, gcd);
            assert_eq!(content, gcd(n, x * z - y * w));
            checks += 1;
            if content > 1 && content < n {
                useful += 1;
            }
        }
    }
    assert_eq!(useful as Z, (p + 1) * (q + 1) * (p + q));
    (primitive_pairs, reached.len(), checks, useful)
}

fn main() {
    println!("N primitive_pairs norm_N_vectors ordered_line_pairs proper_gcds");
    for (p, q) in [(3, 5), (3, 7), (5, 7), (5, 13), (7, 11), (11, 13), (11, 19)] {
        let (pairs, shell, tests, useful) = verify(p, q);
        println!("{} {pairs} {shell} {tests} {useful}", p * q);
    }
}
