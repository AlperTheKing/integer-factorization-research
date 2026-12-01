// Independent finite-divisor and geometry checks. No timing data are used.
fn gcd(a: i128, b: i128) -> i128 {
    let (mut a, mut b) = (a.abs(), b.abs());
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn supported_part(mut value: i128, m: i128) -> i128 {
    assert!(value > 0);
    let mut part = 1;
    loop {
        let common = gcd(value, m);
        if common == 1 {
            return part;
        }
        value /= common;
        part *= common;
    }
}

// Coefficients in order Q², Q, P, P². After multiplication by P^s.
fn numerator(c: &[i128; 4], p: i128, n: i128, s: u32) -> i128 {
    [-2i32, -1, 1, 2]
        .into_iter()
        .zip(c)
        .filter(|(_, a)| **a != 0)
        .map(|(k, a)| a * n.pow((-k).max(0) as u32) * p.pow((s as i32 + k) as u32))
        .sum()
}

fn check_law(c: &[i128; 4], j: i128, m: i128, n: i128) {
    let r = if c[3] != 0 { 2 } else { u32::from(c[2] != 0) };
    let s = if c[0] != 0 { 2 } else { u32::from(c[1] != 0) };
    let degree = r + s;
    let base = numerator(c, j, n, s);
    let delta = |t: i128| {
        let p = j + m * t;
        numerator(c, p, n, s) * j.pow(s) - base * p.pow(s)
    };
    let divisor = (1..=degree).fold(0, |d, t| gcd(d, delta(i128::from(t))));
    let stride = supported_part(divisor, m);
    let factorial: i128 = (1..=i128::from(degree)).product();
    assert_eq!(factorial * m.pow(degree) % stride, 0);
    for t in -7..=9 {
        let p = j + m * t;
        // Cross-multiply two independent rational values term by term modulo stride.
        let common = (p * j).pow(s);
        let d = |x: i128| {
            let mut sum = (c[2] * x + c[3] * x * x) * common;
            if c[1] != 0 {
                sum += c[1] * n * (common / x);
            }
            if c[0] != 0 {
                sum += c[0] * n * n * (common / (x * x));
            }
            sum
        };
        assert_eq!((d(p) - d(j)).rem_euclid(stride), 0);
    }
    if c[0] == 0 && c[3] == 0 {
        let (a, b) = (c[2], c[1]);
        let slope = a * j * j - b * n;
        let exact = m * supported_part(gcd(slope + a * j * m, 2 * a * j * m).max(1), m);
        assert_eq!(stride, exact);
        assert_eq!((2 * m * gcd(slope, m)) % stride, 0);
        if m % 2 == 1 {
            assert_eq!(stride, m * gcd(slope, m));
        }
        if m % 2 == 0 {
            assert_eq!(
                stride % (2 * m * m) == 0,
                (a * j * (j + m) - b * n).rem_euclid(2 * m) == 0
            );
        }
    }
}

fn audit() {
    let mut checks = 0;
    for m in 2..=32 {
        for n in [35, 77, 143] {
            if gcd(n, m) != 1 {
                continue;
            }
            for j in 1..m {
                if gcd(j, m) != 1 {
                    continue;
                }
                for key in 0..81 {
                    let mut code = key;
                    let c: [i128; 4] = std::array::from_fn(|_| {
                        let a = code % 3 - 1;
                        code /= 3;
                        a
                    });
                    if c == [0; 4] {
                        continue;
                    }
                    check_law(&c, j, m, n);
                    checks += 1;
                }
            }
        }
    }
    eprintln!("{checks} primitive polynomial/class configurations passed");
}

#[derive(Copy, Clone)]
struct Choice {
    width: f64,
    a: i64,
    c: i64,
}
impl Choice {
    fn empty() -> Self {
        Self {
            width: f64::INFINITY,
            a: 0,
            c: 0,
        }
    }
    fn key(self) -> (i64, i64, i64) {
        (self.a.abs().max(self.c.abs()), self.a, self.c)
    }
    fn consider(&mut self, other: Self) {
        if other.width < self.width || (other.width == self.width && other.key() < self.key()) {
            *self = other;
        }
    }
}

fn width(a: i64, c: i64) -> f64 {
    let (a, c) = (a as f64, c as f64);
    let (left, right) = (0.5 * a + 2.0 * c, a + c);
    let (mut low, mut high) = (left.min(right), left.max(right));
    if a != 0.0 && (0.25..1.0).contains(&(c / a)) {
        let inner = 2.0 * a.signum() * (a * c).sqrt();
        low = low.min(inner);
        high = high.max(inner);
    }
    high - low
}

fn geometry() {
    println!("m\tclasses\tordinary_mean\tfree_bit_mean\tjoint_mean\tfree_improves\tjoint_improves_over_free");
    for m in [2i64, 6, 10, 14, 18, 22, 30, 42, 60] {
        let modulus = 2 * m;
        let mut best = vec![(Choice::empty(), Choice::empty()); modulus as usize];
        // Index by N^-1 j² mod m, and N^-1 j(j+m) mod 2m.
        for v in 0..modulus {
            if gcd(v as i128, modulus as i128) != 1 {
                continue;
            }
            let slot = &mut best[v as usize];
            for a in 0..=4 * m {
                for c in -4 * m..=4 * m {
                    if a == 0 && c <= 0 {
                        continue;
                    }
                    if (v * a - c).rem_euclid(m) != 0 {
                        continue;
                    }
                    let w = width(a, c) / (m * m) as f64;
                    if a <= 2 * m && c.abs() <= 2 * m {
                        slot.0.consider(Choice { width: w, a, c });
                    }
                    if (v * a - c).rem_euclid(modulus) == 0 {
                        slot.1.consider(Choice {
                            width: w / 2.0,
                            a,
                            c,
                        });
                    }
                }
            }
        }
        let (mut cases, mut saved, mut joint_saved) = (0, 0, 0);
        let (mut first, mut free, mut joint) = (0.0, 0.0, 0.0);
        for n in 1..modulus {
            if gcd(n as i128, modulus as i128) != 1 {
                continue;
            }
            let inverse = (1..modulus).find(|x| x * n % modulus == 1).unwrap();
            for j in 1..m {
                if gcd(j as i128, m as i128) != 1 {
                    continue;
                }
                let v = (inverse * j * (j + m)).rem_euclid(modulus);
                let (x, y) = best[v as usize];
                let bit = (x.a * v - x.c).rem_euclid(modulus) == 0;
                let old = x.width / (if bit { 2.0 } else { 1.0 });
                assert!(y.width <= old + 1e-12);
                first += x.width;
                free += old;
                joint += y.width;
                saved += usize::from(bit);
                joint_saved += usize::from(y.width + 1e-12 < old);
                cases += 1;
            }
        }
        println!(
            "{m}\t{cases}\t{:.10}\t{:.10}\t{:.10}\t{saved}\t{joint_saved}",
            first / cases as f64,
            free / cases as f64,
            joint / cases as f64
        );
    }
}

fn main() {
    audit();
    check_binary_filter();
    geometry();
}

fn check_binary_filter() {
    for (exponent, class_one_count) in [(6u32, 8usize), (8, 16), (10, 48)] {
        let modulus = 1usize << exponent;
        let mut square = vec![false; modulus];
        for x in 0..modulus {
            square[x * x % modulus] = true;
        }
        for b in (1..modulus).step_by(2) {
            let expected = match b % 8 {
                1 => class_one_count,
                5 => modulus / 8,
                _ => modulus / 4,
            };
            let parity = usize::from(b % 4 == 1);
            let hits = (parity..modulus)
                .step_by(2)
                .filter(|s| square[(s * s + modulus - b) % modulus])
                .count();
            assert_eq!(hits, expected);
        }
    }
}
