// An independent ideal-membership search, with the coordinate law checked on an actual curve.
const UNITS: [(i64, i64); 6] = [(1, 0), (-1, 0), (0, 1), (0, -1), (-1, -1), (1, 1)];

fn gcd(mut a: i64, mut b: i64) -> i64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

#[derive(Clone, Copy)]
struct Ideal {
    a: i64,
    b: i64,
}
impl Ideal {
    fn norm(self) -> i64 {
        self.a * self.a + self.a * self.b + self.b * self.b
    }
    fn contains(self, x: i64, y: i64) -> bool {
        let n = self.norm();
        (x * (self.a + self.b) - y * self.b) % n == 0 && (x * self.b + y * self.a) % n == 0
    }
    fn collide(self, i: i64, j: i64) -> bool {
        UNITS.iter().any(|&(x, y)| self.contains(i - j * x, -j * y))
    }
    fn expected(self) -> (i64, i64) {
        if self.b != 0 && self.a != self.b {
            return (self.a, self.b);
        }
        let h = self.norm() / gcd(self.a, self.b);
        let i = h / 2 + 1;
        (i, h - i)
    }
}

#[allow(dead_code)]
mod points {
    include!("../../cm_stage2/check.rs");
    use std::collections::HashMap;
    pub(super) fn actual_curve() {
        let p = 1_000_159;
        let r = 1_001_527;
        assert!(prime(p) && prime(r));
        assert_eq!(843 * 843 + 843 * 263 + 263 * 263, r);
        let f = Field::new(p);
        let q = Some((3, 5));
        let orbit = f.orbit(q);
        assert_eq!(orbit.len(), r as usize);
        let mut ordinary = HashMap::new();
        let mut folded = HashMap::new();
        let mut earliest = None;
        let mut earliest_fold = None;
        for (i, &pt) in orbit.iter().enumerate().skip(1) {
            let x = pt.unwrap().0;
            if earliest_fold.is_none() {
                if let Some(j) = folded.insert(cube(x, p), i) {
                    earliest_fold = Some((i, j));
                }
            }
            if let Some(j) = ordinary.insert(x, i) {
                earliest = Some((i, j));
                break;
            }
        }
        assert_eq!(earliest_fold, Some((843, 263)));
        assert_eq!(earliest, Some((500764, 500763)));
        println!("curve p={p}, order={r}, folded={earliest_fold:?}, ordinary={earliest:?}");
    }

    pub(super) fn small_prime_orders() -> (usize, usize) {
        let mut counts = [0; 2];
        for p in (5..=73).filter(|&p| prime(p)) {
            let f = Field::new(p);
            for b in 1..p {
                let mut visited = HashSet::new();
                for x in 0..p {
                    for y in 0..p {
                        if y * y % p != (cube(x, p) + b) % p || visited.contains(&(x, y)) {
                            continue;
                        }
                        let v = f.orbit(Some((x, y)));
                        let r = v.len() as u64;
                        for (j, t) in v.iter().enumerate().skip(1) {
                            if gcd(j as u64, r) == 1 {
                                visited.insert(t.unwrap());
                            }
                        }
                        if r <= 3 || !prime(r) {
                            continue;
                        }
                        let stable = f.zeta.is_some_and(|z| v.contains(&Some((z * x % p, y))));
                        let mut seen = HashMap::new();
                        let first = v
                            .iter()
                            .enumerate()
                            .skip(1)
                            .find_map(|(i, pt)| {
                                let u = cube(pt.unwrap().0, p);
                                seen.insert(u, i as u64).map(|j| (i as u64, j))
                            })
                            .unwrap();
                        if stable {
                            let mut witness = None;
                            for a in 2..=r.isqrt() {
                                for b in 1..a {
                                    if a * a + a * b + b * b == r {
                                        assert!(witness.replace((a, b)).is_none());
                                    }
                                }
                            }
                            assert_eq!(Some(first), witness);
                        } else {
                            assert_eq!(first, (r / 2 + 1, r / 2));
                        }
                        counts[usize::from(stable)] += 1;
                    }
                }
            }
        }
        (counts[0], counts[1])
    }
}
fn main() {
    let mut interior = 0;
    let mut boundary = 0;
    for a in 1..=96 {
        for b in 0..=a {
            let ideal = Ideal { a, b };
            let h = ideal.norm() / gcd(a, b);
            if h < 4 {
                continue;
            }
            let (last, baby) = ideal.expected();
            for i in 2..last {
                assert!(
                    (1..i).all(|j| !ideal.collide(i, j)),
                    "{a},{b} before {last}"
                );
            }
            assert!(ideal.collide(last, baby));
            if b > 0 && a > b {
                assert_eq!(
                    (1..last)
                        .filter(|&j| ideal.collide(last, j))
                        .collect::<Vec<_>>(),
                    vec![b]
                );
                interior += 1;
            } else {
                boundary += 1;
            }
        }
    }
    let (unstable, stable) = points::small_prime_orders();
    println!(
        "{interior} interior ideals, {boundary} boundary ideals; {stable} stable and {unstable} other prime-order subgroups over small fields"
    );
    points::actual_curve();
}
