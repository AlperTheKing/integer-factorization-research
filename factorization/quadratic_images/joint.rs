// Standalone oracle for paired local trace indices. All fixtures fit in i128.
use std::collections::BTreeSet;

type Int = i128;

fn inverse(x: Int, modulus: Int) -> Int {
    let (mut r, mut next) = (modulus, x.rem_euclid(modulus));
    let (mut u, mut v) = (0, 1);
    while next != 0 {
        let q = r / next;
        (r, next) = (next, r - q * next);
        (u, v) = (v, u - q * v);
    }
    assert_eq!(r, 1);
    u.rem_euclid(modulus)
}

#[derive(Copy, Clone)]
struct Trace {
    a: Int,
    b: Int,
}

impl Trace {
    fn value(self, x: Int, n: Int, modulus: Int) -> Int {
        (self.a * n * inverse(x, modulus) + self.b * x).rem_euclid(modulus)
    }

    fn coefficients(self, sigma: Int, n: Int, m: Int) -> (Int, Int) {
        let difference = self.b * sigma.pow(2) - self.a * n;
        assert_eq!(difference % m, 0);
        let inv = inverse(sigma, m);
        (
            (self.a * n * inv.pow(3)).rem_euclid(m),
            ((difference / m) * inv.pow(2)).rem_euclid(m),
        )
    }

    fn index(self, t: Int, sigma: Int, n: Int, m: Int) -> Int {
        let cube = m.pow(3);
        let difference =
            (self.value(sigma + m * t, n, cube) - self.value(sigma, n, cube)).rem_euclid(cube);
        assert_eq!(difference % m.pow(2), 0);
        difference / m.pow(2)
    }
}

fn check(n: Int, sigma: Int, m: Int, shear: Int, swap: bool) -> (usize, usize, usize) {
    let eta = (n * inverse(sigma, m).pow(2)).rem_euclid(m);
    let first = Trace { a: 1, b: eta };
    let second = Trace {
        a: shear,
        b: shear * eta + m,
    };
    let (r, s) = if swap {
        (second, first)
    } else {
        (first, second)
    };
    let sign = (r.a * s.b - s.a * r.b) / m;
    assert_eq!(sign.abs(), 1);
    let (a, b) = r.coefficients(sigma, n, m);
    let (c, d) = s.coefficients(sigma, n, m);
    let det = (a * d - b * c).rem_euclid(m);
    assert_eq!(det, (sign * n * inverse(sigma, m).pow(3)).rem_euclid(m));
    let inv_det = inverse(det, m);

    // Construct the independent oracle from the original rational functions mod m^3.
    let mut image = BTreeSet::new();
    let mut first_values = BTreeSet::new();
    let mut second_values = BTreeSet::new();
    for t in 0..m {
        let x = r.index(t, sigma, n, m);
        let y = s.index(t, sigma, n, m);
        assert_eq!((sign * (r.a * y - s.a * x)).rem_euclid(m), t);
        assert!(image.insert((x, y)));
        first_values.insert(x);
        second_values.insert(y);
    }
    // Test the conic criterion on the entire ambient square, including negatives.
    for x in 0..m {
        for y in 0..m {
            let t = ((a * y - c * x) * inv_det).rem_euclid(m);
            let square = ((d * x - b * y) * inv_det).rem_euclid(m);
            assert_eq!(image.contains(&(x, y)), t.pow(2).rem_euclid(m) == square);
        }
    }
    (first_values.len(), second_values.len(), image.len())
}

fn main() {
    let fixtures = [
        (3, 1),
        (5, 2),
        (7, 4),
        (9, 2),
        (11, 3),
        (25, 3),
        (35, 31),
        (49, 5),
        (77, 6),
        (101, 11),
    ];
    let mut cases = 0;
    let mut pairs = 0;
    for (m, sigma) in fixtures {
        for n in [2 * m + 1, 17 * m - 2] {
            for shear in [-3, 0, 1, 2] {
                for swap in [false, true] {
                    let (_, _, joint) = check(n, sigma, m, shear, swap);
                    assert_eq!(joint as Int, m);
                    cases += 1;
                    pairs += m.pow(2);
                }
            }
        }
    }
    let (left, right, joint) = check(2 * 101 + 1, 11, 101, 2, false);
    assert_eq!((left, right, joint), (51, 51, 101));
    println!("fixtures={cases} ambient_pairs_checked={pairs}");
    println!(
        "modulus=101 first={left} second={right} joint={joint} marginal_product={}",
        left * right
    );
}
