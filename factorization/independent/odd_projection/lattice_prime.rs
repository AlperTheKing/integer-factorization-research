// Exhaustive positive triple test using a scalar Rust divisibility predicate.
#[allow(dead_code)]
#[path = "lattice.rs"]
mod lattice;
use std::collections::HashMap;
use std::io::{self, BufRead};

const B: u64 = 16_384;
const H: i128 = (B * B * B) as i128;

struct SmallPrime {
    p: u64,
    cube: u64,
    inv: u64,
    max_quot: u64,
}

struct PrimeTriples {
    primes: Vec<SmallPrime>,
    double: Vec<u32>,
}

impl PrimeTriples {
    fn new() -> Self {
        let mut ps = vec![2u64];
        for p in (3..=B).step_by(2) {
            if ps.iter().take_while(|&&q| q * q <= p).all(|q| p % q != 0) {
                ps.push(p);
            }
        }
        let mut double = vec![1];
        for (i, &p) in ps.iter().enumerate() {
            double.push(p as u32);
            double.extend(ps[i..].iter().map(|q| (p * q) as u32));
        }
        double.sort_unstable();
        let primes = ps
            .into_iter()
            .map(|p| {
                let mut inv = p;
                for _ in 0..6 {
                    inv = inv.wrapping_mul(2u64.wrapping_sub(inv.wrapping_mul(p)));
                }
                SmallPrime {
                    p,
                    cube: p * p * p,
                    inv,
                    max_quot: u64::MAX / p,
                }
            })
            .collect();
        Self { primes, double }
    }

    fn is_double(&self, n: u64) -> bool {
        n <= B * B && self.double.binary_search(&(n as u32)).is_ok()
    }

    fn contains(&self, n: u64) -> bool {
        if n % 2 == 0 {
            return self.is_double(n / 2);
        }
        if self.is_double(n) {
            return true;
        }
        for p in self.primes.iter().skip(1).take_while(|p| p.cube <= n) {
            let quot = n.wrapping_mul(p.inv);
            if quot <= p.max_quot {
                return self.is_double(quot);
            }
        }
        false
    }

    fn factors(&self, mut n: u64) -> [u64; 3] {
        let mut out = Vec::new();
        for q in &self.primes {
            while n % q.p == 0 {
                out.push(q.p);
                n /= q.p;
            }
        }
        assert_eq!(n, 1);
        assert!(out.len() <= 3);
        while out.len() < 3 {
            out.insert(0, 1);
        }
        out.try_into().unwrap()
    }
}

fn clamp_i(w: i128, shift: i128, box_height: i128) -> (i128, i128) {
    if w > 0 {
        (
            -((shift - 1).div_euclid(w)),
            (box_height - shift).div_euclid(w),
        )
    } else {
        let mag = -w;
        (
            -((box_height - shift).div_euclid(mag)),
            (shift - 1).div_euclid(mag),
        )
    }
}

fn search(
    n: i128,
    z: i128,
    triples: &PrimeTriples,
    box_height: i128,
    count: &mut u64,
) -> Option<(u64, u64)> {
    let (s, t) = lattice::basis_at_sqrt(n, z);
    let j_max = box_height * (s.0.abs() + s.1.abs()) / n;
    for j in -j_max..=j_max {
        let (ax, ay) = (j * t.0, j * t.1);
        let (lx, hx) = clamp_i(s.0, ax, box_height);
        let (ly, hy) = clamp_i(s.1, ay, box_height);
        let lo = lx.max(ly);
        let hi = hx.min(hy);
        for i in lo..=hi {
            *count += 1;
            let a = (i * s.0 + ax) as u64;
            let b = (i * s.1 + ay) as u64;
            if triples.contains(a) && triples.contains(b) {
                let (mut g, mut h) = (a, b);
                while h > 0 {
                    (g, h) = (h, g % h);
                }
                let (mut f, mut h) = (i128::from(g), n);
                while h > 0 {
                    (f, h) = (h, f % h);
                }
                if f == 1 {
                    return Some((a / g, b / g));
                }
            }
        }
    }
    None
}

type Root = (i128, i128, usize, usize);

fn main() {
    let panel =
        std::fs::read_to_string(std::env::args().nth(1).expect("supply panel TSV")).unwrap();
    let mut roots: HashMap<(i128, bool), Vec<Root>> = HashMap::new();
    for line in io::stdin().lock().lines().skip(1) {
        let line = line.unwrap();
        let r: Vec<_> = line.split('\t').collect();
        let h: i128 = r[7].parse().unwrap();
        if h <= H {
            let n = i128::from_str_radix(r[3], 16).unwrap();
            let dp = r[4].parse().unwrap();
            let dq = r[5].parse().unwrap();
            let z = r[6].parse().unwrap();
            roots.entry((n, dp == dq)).or_default().push((h, z, dp, dq));
        }
    }
    let triples = PrimeTriples::new();
    println!("seed\tid\tbits\tn_hex\tscope\troots_in_box\tbox_pairs_tested\tfound\torder_p\torder_q\ta1\ta2\ta3\tb1\tb2\tb3");
    for line in panel.lines().skip(1) {
        let r: Vec<_> = line.split('\t').collect();
        let n = i128::from_str_radix(r[3], 16).unwrap();
        for (is_equal, scope) in [(true, "equal"), (false, "unequal")] {
            let list = roots.entry((n, is_equal)).or_default();
            list.sort_unstable();
            let mut tested = 0;
            let hit = list.iter().find_map(|&(_, z, dp, dq)| {
                search(n, z, &triples, H, &mut tested).map(|(a, b)| (dp, dq, a, b))
            });
            print!(
                "{}\t{}\t{}\t{}\t{scope}\t{}\t{tested}\t",
                r[0],
                r[1],
                r[2],
                r[3],
                list.len()
            );
            if let Some((dp, dq, a, b)) = hit {
                let [a1, a2, a3] = triples.factors(a);
                let [b1, b2, b3] = triples.factors(b);
                println!("1\t{dp}\t{dq}\t{a1}\t{a2}\t{a3}\t{b1}\t{b2}\t{b3}");
            } else {
                println!("0\t-\t-\t-\t-\t-\t-\t-\t-");
            }
        }
    }
}

#[cfg(test)]
mod checks {
    use super::*;

    fn reference(mut value: u64) -> bool {
        if value == 0 {
            return false;
        }
        let mut count = 0;
        let mut p = 2;
        while p <= B && p * p <= value {
            while value % p == 0 {
                count += 1;
                value /= p;
            }
            if count > 3 {
                return false;
            }
            p = if p == 2 { 3 } else { p + 2 };
        }
        if value > 1 {
            count += 1;
        }
        count <= 3 && value <= B
    }

    #[test]
    fn divisibility_predicate_and_positive_box() {
        let triples = PrimeTriples::new();
        for value in 1..=20_000 {
            assert_eq!(triples.contains(value), reference(value));
        }
        let mut x: u64 = 124879;
        for _ in 0..10_000 {
            x = x.wrapping_mul(6364136223846793005).wrapping_add(1);
            let value = 1 + x % H as u64;
            assert_eq!(triples.contains(value), reference(value));
        }
        let sample = [1, 2, 3, 127, 997, 5749, 16381];
        for a in sample {
            for b in sample {
                for c in sample {
                    assert!(triples.contains(a * b * c));
                }
            }
        }
        for (p, q) in [(5, 7), (7, 13), (17, 23), (31, 37)] {
            let n = p * q;
            for z in 2..n {
                if z % p == 0 || z % q == 0 {
                    continue;
                }
                for h in [3, 8, 19] {
                    let direct = (1..=h).any(|a| {
                        (1..=h).any(|b| {
                            a % p != 0
                                && a % q != 0
                                && b % p != 0
                                && b % q != 0
                                && (a - z * b) % n == 0
                                && reference(a as u64)
                                && reference(b as u64)
                        })
                    });
                    let hit = search(n, z, &triples, h, &mut 0);
                    assert_eq!(hit.is_some(), direct, "n={n}, z={z}, h={h}");
                }
            }
        }
    }
}
