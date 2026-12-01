//! Small-modulus exact check. Polynomial multiplication and division here use
//! schoolbook arithmetic. This implementation verifies identities and scheduling.
type Poly = Vec<u64>;

fn mul(f: &[u64], g: &[u64], n: u64) -> Poly {
    let mut product = vec![0; f.len() + g.len() - 1];
    for (i, &a) in f.iter().enumerate() {
        for (j, &b) in g.iter().enumerate() {
            product[i + j] = (product[i + j] + a * b) % n;
        }
    }
    product
}

fn monic_rem(f: &[u64], g: &[u64], n: u64) -> Poly {
    assert_eq!(g.last(), Some(&1));
    let mut r = f.to_vec();
    while r.len() >= g.len() {
        let degree_difference = r.len() - g.len();
        let lead = r.pop().unwrap();
        for (i, &c) in g[..g.len() - 1].iter().enumerate() {
            let x = &mut r[i + degree_difference];
            *x = (*x + n - lead * c % n) % n;
        }
    }
    r
}

fn product_tree(leaves: Vec<Poly>, n: u64) -> Vec<Vec<Poly>> {
    let mut tree = vec![leaves];
    while tree.last().unwrap().len() > 1 {
        let parents = tree
            .last()
            .unwrap()
            .chunks(2)
            .map(|children| {
                if children.len() == 2 {
                    mul(&children[0], &children[1], n)
                } else {
                    children[0].clone()
                }
            })
            .collect();
        tree.push(parents);
    }
    tree
}

fn remainders(f: &[u64], leaves: Vec<Poly>, n: u64) -> Vec<Poly> {
    let tree = product_tree(leaves, n);
    let mut rs = vec![monic_rem(f, &tree.last().unwrap()[0], n)];
    for layer in tree[..tree.len() - 1].iter().rev() {
        rs = layer
            .iter()
            .enumerate()
            .map(|(j, g)| monic_rem(&rs[j / 2], g, n))
            .collect();
    }
    rs
}

#[derive(Clone, Copy)]
struct Interval {
    a: u64,
    b: u64,
    c: u64,
    start: u64,
    len: u64,
}

impl Interval {
    fn eval(self, x: u64, n: u64) -> u64 {
        ((self.a * (x % n) + self.b) % n * (x % n) + self.c) % n
    }
}

fn pow_mod(mut a: u64, mut k: u64, n: u64) -> u64 {
    let mut r = 1;
    while k != 0 {
        if k & 1 != 0 {
            r = r * a % n;
        }
        a = a * a % n;
        k >>= 1;
    }
    r
}

fn shared(intervals: &[Interval], n: u64, largest: u64) -> Vec<u64> {
    assert!(largest.is_power_of_two());
    let mut taken = vec![0; intervals.len()];
    let mut values = vec![1; intervals.len()];
    let mut h = largest;
    while h != 0 {
        let mut leaves = vec![];
        let mut blocks = vec![];
        for (i, &p) in intervals.iter().enumerate() {
            // Brute-force inversion is only for the small inputs of this check.
            let inv = (1..n).find(|&x| x * p.a % n == 1).unwrap();
            while p.len - taken[i] >= h {
                let s = (p.start + taken[i]) % n;
                let b = (n - (2 * s + p.b * inv) % n) % n;
                let c = p.eval(s, n) * inv % n;
                leaves.push(vec![c, b, 1]);
                blocks.push((i, b, c));
                taken[i] += h;
            }
        }
        if !leaves.is_empty() {
            let linear = (0..h).map(|j| vec![j % n, 1]).collect();
            let factorial = product_tree(linear, n);
            let rs = remainders(&factorial.last().unwrap()[0], leaves, n);
            for ((i, b, c), r) in blocks.into_iter().zip(rs) {
                let v = r[0];
                let u = r.get(1).copied().unwrap_or(0);
                let norm = (v * v + n - b * u % n * v % n + c * u % n * u) % n;
                values[i] = values[i] * pow_mod(intervals[i].a, h, n) % n * norm % n;
            }
        }
        h >>= 1;
    }
    values
}

fn check_root_counts() {
    let mut prime_cases = 0;
    for p in [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43u64] {
        for length in 0..=p + 3 {
            let mut hit = 0;
            for b in 0..p {
                for c in 0..p {
                    if (13..13 + length).any(|x| (x * x + b * x + c) % p == 0) {
                        hit += 1;
                    }
                }
            }
            let m = p.min(length);
            assert_eq!(hit, m * p - m * m.saturating_sub(1) / 2);
            prime_cases += 1;
        }
    }
    let (p, q, h) = (7u64, 11u64, 5u64);
    let n = p * q;
    let mut split = 0;
    for b in 0..n {
        for c in 0..n {
            let hit = |r| (0..h).any(|x| (x * x + b * x + c) % r == 0u64);
            if hit(p) != hit(q) {
                split += 1;
            }
        }
    }
    let hits = |r| h * r - h * (h - 1) / 2;
    assert_eq!(
        split,
        hits(p) * (q * q - hits(q)) + hits(q) * (p * p - hits(p))
    );
    println!(
        "exact prime/length root counts: {prime_cases}; semiprime single-gcd splits: {split}/{}",
        n * n
    );
}

fn main() {
    check_root_counts();
    let mut checked = 0;
    let mut zero = 0;
    for n in 2..=95 {
        let units: Vec<_> = (1..n).filter(|&a| (1..n).any(|u| a * u % n == 1)).collect();
        let mut intervals = vec![];
        for i in 0..96u64 {
            intervals.push(Interval {
                a: units[(i as usize) % units.len()],
                b: (3 * i * i + 7) % n,
                c: (5 * i + 4) % n,
                start: 817 * i + 3,
                len: (7 * i + n) % 43,
            });
        }
        // Each duplicate also exercises coincident leaves over nonreduced rings.
        intervals.push(intervals[2]);
        let expected: Vec<_> = intervals
            .iter()
            .map(|p| (p.start..p.start + p.len).fold(1, |v, j| v * p.eval(j, n) % n))
            .collect();
        for largest in [1, 2, 4, 8, 16, 32] {
            assert_eq!(shared(&intervals, n, largest), expected);
            checked += expected.len();
            zero += expected.iter().filter(|&&v| v == 0).count();
        }
    }
    println!("interval products verified: {checked}; zero products: {zero}");
}
