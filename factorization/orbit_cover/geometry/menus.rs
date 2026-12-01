//! Integer ranges in the projected coefficient lattice. No modular collision timings.
mod pieces;
use std::collections::BTreeSet;

type Z = i128;

fn gcd(mut a: Z, mut b: Z) -> Z {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a.abs()
}
fn inverse(a: Z, modulus: Z) -> Z {
    let (mut r, mut s, mut u, mut v) = (a, modulus, 1, 0);
    while s != 0 {
        let q = r / s;
        (r, s) = (s, r - q * s);
        (u, v) = (v, u - q * v);
    }
    assert_eq!(r, 1);
    u.rem_euclid(modulus)
}
fn ceildiv(x: Z, d: Z) -> Z {
    -(-x).div_euclid(d)
}

#[derive(Clone, Copy)]
struct Bound {
    floor: Z,
    ceil: Z,
}
impl Bound {
    fn ratio(n: Z, d: Z) -> Self {
        Self {
            floor: n.div_euclid(d),
            ceil: ceildiv(n, d),
        }
    }
    fn radical(scale: Z, n: Z) -> Self {
        let sq = scale * scale * n;
        let floor = sq.isqrt();
        let ceil = floor + Z::from(floor * floor != sq);
        if scale >= 0 {
            Self { floor, ceil }
        } else {
            Self {
                floor: -ceil,
                ceil: -floor,
            }
        }
    }
}

#[derive(Clone, Copy, Debug)]
struct Row {
    a: Z,
    c: Z,
    residue: Z,
    lo: Z,
    hi: Z,
}
impl Row {
    fn len(self) -> Z {
        (self.hi - self.lo + 1).max(0)
    }
    fn key(self) -> (Z, Z, Z, Z) {
        (self.len(), self.a.abs().max(self.c.abs()), self.a, self.c)
    }
    fn check(self, n: Z, m: Z, p: Z) {
        let q = n / p;
        assert_eq!(p * q, n);
        let s = self.a * p + self.c * q;
        assert_eq!(s.rem_euclid(m * m), self.residue);
        let idx = (s - self.residue) / (m * m);
        assert!((self.lo..=self.hi).contains(&idx));
        assert_eq!(
            s * s - 4 * self.a * self.c * n,
            (self.a * p - self.c * q).pow(2)
        );
    }
}

fn row(n: Z, u: Z, m: Z, a: Z, c: Z, residue: Z, small: bool) -> Row {
    let left = Bound::ratio(a * n + c * u * u, u);
    let right = if small {
        Bound::radical(a + c, n)
    } else {
        Bound::ratio(a * u * u + c * n, u)
    };
    let mut min_ceil = left.ceil.min(right.ceil);
    let mut max_floor = left.floor.max(right.floor);
    if c > 0 && c * u * u >= a * n && (if small { c <= a } else { c * n <= a * u * u }) {
        let stationary = Bound::radical(2, a * c * n);
        min_ceil = min_ceil.min(stationary.ceil);
        max_floor = max_floor.max(stationary.floor);
    }
    Row {
        a,
        c,
        residue,
        lo: ceildiv(min_ceil - residue, m * m),
        hi: (max_floor - residue).div_euclid(m * m),
    }
}

#[derive(Clone, Copy)]
struct Choices {
    small: Row,
    full: Row,
}
fn best(n: Z, u: Z, m: Z, j: Z, ninv: Z) -> Choices {
    let mut optimum: Option<Choices> = None;
    let jinv = inverse(j, m * m);
    let slope = j * j * ninv % m;
    for a in 1..=m {
        let mut c = (a * slope).rem_euclid(m) - m;
        while c <= m {
            if c != 0 {
                let residue = (a * j + c * (n % (m * m)) * jinv).rem_euclid(m * m);
                let small = row(n, u, m, a, c, residue, true);
                let full = row(n, u, m, a, c, residue, false);
                if let Some(ref mut old) = optimum {
                    if small.key() < old.small.key() {
                        old.small = small;
                    }
                    if full.key() < old.full.key() {
                        old.full = full;
                    }
                } else {
                    optimum = Some(Choices { small, full });
                }
            }
            c += m;
        }
    }
    optimum.expect("search box contains (m,m)")
}

#[derive(Clone, Copy)]
struct Orbit {
    left: Z,
    right: Z,
    paired: Z,
    full: Z,
}
#[derive(Clone, Copy)]
enum Policy {
    All,
    Paired,
    Mixed,
    Full,
}
fn cost(orbits: &[Orbit], r: Z, policy: Policy) -> (Z, Z) {
    let mut giants = 0;
    for o in orbits {
        let split = ceildiv(o.left, r) + ceildiv(o.right, r);
        let paired = ceildiv(o.paired, r);
        giants += match policy {
            Policy::All => split,
            Policy::Paired => paired,
            Policy::Mixed => split.min(paired),
            Policy::Full => ceildiv(o.full, r),
        };
    }
    (r + giants, giants)
}
fn optimum(orbits: &[Orbit], policy: Policy) -> (Z, Z, Z) {
    let (v, g) = cost(orbits, 1, policy);
    let mut best = (v, 1, g);
    let mut r = 2;
    while r <= best.0 {
        let (v, g) = cost(orbits, r, policy);
        best = best.min((v, r, g));
        r += 1;
    }
    best
}

fn random(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e3779b97f4a7c15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}
fn prime(x: Z) -> bool {
    x >= 2 && (2..=x.isqrt()).all(|d| x % d != 0)
}
fn draw(bits: u32, state: &mut u64) -> Z {
    let lo = 1u64 << (bits - 1);
    loop {
        let p = (lo | (random(state) & (lo - 1)) | 1) as Z;
        if prime(p) {
            return p;
        }
    }
}

fn run(panel: usize, bits: u32, p: Z, q: Z, m: Z) {
    let n = p * q;
    let u = 1 << (bits / 2);
    let ninv = inverse(n % m, m);
    let mut orbits = Vec::new();
    let mut valid_count = 0;
    let mut fixed = 0;
    for j in 1..m {
        if gcd(j, m) != 1 {
            continue;
        }
        let other = (n % m) * inverse(j, m) % m;
        if j > other {
            continue;
        }
        let l = best(n, u, m, j, ninv);
        let h = if j == other {
            l
        } else {
            best(n, u, m, other, ninv)
        };
        assert_eq!(l.full.len(), h.full.len());
        let mut choices = vec![(j, l)];
        if other != j {
            choices.push((other, h));
        } else {
            fixed += 1;
        }
        for &(cls, ch) in &choices {
            if p % m == cls {
                ch.small.check(n, m, p);
                ch.full.check(n, m, p);
                valid_count += 1;
            }
            if q % m == cls {
                ch.full.check(n, m, q);
                valid_count += 1;
            }
        }
        orbits.push(Orbit {
            left: l.small.len(),
            right: if other == j { 0 } else { h.small.len() },
            paired: if other == j {
                l.small.len()
            } else {
                l.full.len()
            },
            full: l.full.len(),
        });
    }
    assert_eq!(valid_count, 2);
    let (ca, ra, ga) = optimum(&orbits, Policy::All);
    let (cp, rp, gp) = optimum(&orbits, Policy::Paired);
    let (cm, rm, gm) = optimum(&orbits, Policy::Mixed);
    let phi = 2 * orbits.len() - fixed;
    println!("{panel}\t{bits}\t{n}\t{p}\t{q}\t{m}\t{phi}\t{fixed}\t{}\t{}\t{}\t{}\t{}\t{ca}\t{ra}\t{ga}\t{cp}\t{rp}\t{gp}\t{cm}\t{rm}\t{gm}\t{}\t{}",
        orbits.len(),cost(&orbits,1,Policy::All).1,cost(&orbits,1,Policy::Paired).1,
        cost(&orbits,1,Policy::Mixed).1,optimum(&orbits,Policy::Full).0,
        cost(&orbits,ra,Policy::Paired).0,cost(&orbits,ra,Policy::Mixed).0);
}

// Check the captured integer interval independently via exact inequalities.
// For y=(m²k+residue), membership in f([l,h]) means
// aP²-yP+cN=0 has a positive root in [l,h].
fn direct(n: Z, u: Z, a: Z, c: Z, y: Z, small: bool) -> bool {
    let disc = y * y - 4 * a * c * n;
    if disc < 0 {
        return false;
    }
    // Evaluate the residual quadratic at P=N/u and P=U or sqrt(N).
    let left = (a * n * n - y * n * u + c * n * u * u).signum();
    let right = if small {
        let z = (a + c) * n;
        if z.signum() != y.signum() {
            (z.signum() - y.signum()).signum()
        } else {
            z.signum() * (z * z - y * y * n).signum()
        }
    } else {
        (a * u * u - y * u + c * n).signum()
    };
    if left * right <= 0 {
        return true;
    }
    if left < 0 {
        return false;
    }
    let vertex_inside = y * u >= 2 * a * n
        && if small {
            y >= 0 && y * y <= 4 * a * a * n
        } else {
            y <= 2 * a * u
        };
    vertex_inside
}
fn audit() {
    let mut checked = 0;
    for n in [143, 187, 221, 247, 299, 323] {
        let u = 20;
        for m in [3, 5, 7] {
            if gcd(m, n) != 1 {
                continue;
            }
            for j in 1..m {
                for a in 1..=m {
                    for c in -m..=m {
                        if c == 0 || (a * j * j - c * n) % m != 0 {
                            continue;
                        }
                        let z = (a * j + c * (n % (m * m)) * inverse(j, m * m)).rem_euclid(m * m);
                        for small in [false, true] {
                            let band = row(n, u, m, a, c, z, small);
                            for k in -60..=60 {
                                assert_eq!(
                                    direct(n, u, a, c, m * m * k + z, small),
                                    (band.lo..=band.hi).contains(&k)
                                );
                                checked += 1;
                            }
                        }
                    }
                }
            }
        }
    }
    eprintln!("verified {checked} candidate-interval membership tests");
}
fn main() {
    if std::env::args().nth(1).as_deref() == Some("sieve") {
        pieces::measure_sieved();
        return;
    }
    if std::env::args().nth(1).as_deref() == Some("pieces") {
        pieces::measure();
        return;
    }
    if std::env::args().nth(1).as_deref() == Some("audit") {
        audit();
        pieces::audit_sieved();
        return;
    }
    println!("panel\tbits\tn\tp\tq\tm\tunits\tfixed\torbits\tall_candidates\tpair_candidates\tmixed_candidates\tfull_singleton_cost\tall_cost\tall_babies\tall_giants\tpair_cost\tpair_babies\tpair_giants\tmixed_cost\tmixed_babies\tmixed_giants\tpair_fixed_babies_cost\tmixed_fixed_babies_cost");
    let mut seen = BTreeSet::new();
    for (panel, seed) in [0x1c358bd763ef90a4, 0x5b97e22346fc8a1d]
        .into_iter()
        .enumerate()
    {
        let mut state = seed;
        for bits in [28, 36, 44, 48] {
            let mut count = 0;
            while count < 12 {
                let x = draw(bits / 2, &mut state);
                let y = draw(bits / 2, &mut state);
                let (p, q) = (x.min(y), x.max(y));
                let n = p * q;
                if p == q || n < 1 << (bits - 1) || !seen.insert(n) {
                    continue;
                }
                for m in [15, 31, 60, 97, 105, 210, 211] {
                    run(panel + 1, bits, p, q, m);
                }
                count += 1;
            }
        }
    }
}
