// Check the marked-point orbit parametrization and class counts without ECM code.
use std::collections::{BTreeMap, BTreeSet};

fn pow(mut a: u64, mut e: u64, p: u64) -> u64 {
    let mut v = 1;
    while e > 0 {
        if e & 1 != 0 {
            v = v * a % p;
        }
        a = a * a % p;
        e >>= 1;
    }
    v
}

fn primes(limit: usize) -> Vec<u64> {
    let mut sieve = vec![true; limit + 1];
    for k in 2..=limit.isqrt() {
        if sieve[k] {
            for j in (k * k..=limit).step_by(k) {
                sieve[j] = false;
            }
        }
    }
    (5..=limit)
        .filter(|k| sieve[*k])
        .map(|k| k as u64)
        .collect()
}

fn orbit(p: u64) -> (u64, u64) {
    let g = if p % 3 == 1 { 6 } else { 2 };
    let cls = |b| pow(b, (p - 1) / g, p);
    let inv: Vec<u64> = (0..p).map(|x| pow(x, p - 2, p)).collect();
    let mut seen = vec![false; (p * p) as usize];
    let mut n_bulk = 0;
    let mut max_six = 0;
    for t in 2..p {
        let v = (1 + p - t) % p;
        let b0 = t * t % p * v % p;
        for u in 1..p {
            let x = t * u % p * u % p;
            let y = x * u % p;
            let b = (y * y % p + p - x * x % p * x % p) % p;
            assert_eq!(b, b0 * pow(u, 6, p) % p);
            assert_eq!(t, x * x % p * x % p * inv[(y * y % p) as usize] % p);
            let index = (x * p + y) as usize;
            assert!(!seen[index]);
            seen[index] = true;
            n_bulk += 1;
        }
        let transforms = [
            t,
            v,
            inv[t as usize],
            inv[v as usize],
            (p - t) * inv[v as usize] % p,
            (p - v) * inv[t as usize] % p,
        ];
        let classes = transforms.map(|w| cls(w * w % p * ((p + 1 - w) % p) % p));
        let distinct: BTreeSet<_> = classes.into_iter().collect();
        if g == 6 {
            assert!(distinct.len() <= 5);
            max_six = max_six.max(distinct.len() as u64);
            let chi = |w| pow(w, (p - 1) / 2, p);
            let signs = transforms.map(|w| chi((1 + p - w) % p));
            assert_eq!(signs[0], signs[4]);
            assert_eq!(signs[1], signs[5]);
            assert_eq!(signs[2], signs[3]);
        }
    }
    for x in 0..p {
        for y in 0..p {
            assert_eq!(
                seen[(x * p + y) as usize],
                x != 0 && y != 0 && x * x % p * x % p != y * y % p
            );
        }
    }
    assert_eq!(n_bulk, (p - 1) * (p - 2));
    (n_bulk, max_six)
}

// Recover the template from its original bounded integer search.
fn recover_catalog() {
    const LIMIT: i64 = 2_000 * 32;
    let mut marks = vec![(0i32, 0i32); (2 * LIMIT + 1) as usize];
    let mut probes = 0;
    for x in -41i64..=6_000 {
        if x == 0 || x.pow(3) + LIMIT < 1 {
            continue;
        }
        let first = ((x.pow(3) - LIMIT - 1).max(0) as u64).isqrt() + 1;
        let last = ((x.pow(3) + LIMIT) as u64).isqrt();
        for y in first..=last {
            let y = y as i64;
            let b = y * y - x.pow(3);
            probes += 1;
            let index = (b + LIMIT) as usize;
            if b != 0 && marks[index].1 == 0 && (x.pow(4) - 8 * b * x) % (4 * y * y) != 0 {
                marks[index] = (x as i32, y as i32);
            }
        }
    }
    let bases: Vec<_> = (-2_000..=2_000)
        .filter(|b| (0..6).all(|k| marks[((b << k) + LIMIT) as usize].1 != 0))
        .collect();
    assert_eq!(bases, vec![1593]);
    let points = std::array::from_fn::<_, 6, _>(|k| marks[((1593 << k) + LIMIT) as usize]);
    assert_eq!(
        points,
        [
            (7, 44),
            (15, 81),
            (-11, 71),
            (-14, 100),
            (16, 172),
            (-23, 197)
        ]
    );
    println!(
        "catalog search: {probes} integral pairs, {} bytes in the mark table",
        std::mem::size_of_val(&*marks)
    );
}
fn main() {
    recover_catalog();
    let mut count = 0;
    let mut max_seen = 0;
    let mut histogram = BTreeMap::new();
    for p in primes(1_000_000) {
        if p <= 251 {
            let (n, m) = orbit(p);
            count += n;
            max_seen = max_seen.max(m);
        }
        if p % 3 != 1 || 1593 % p == 0 {
            continue;
        }
        let image = pow(2, (p - 1) / 6, p);
        let order = (1..=6).find(|k| pow(image, *k, p) == 1).unwrap();
        let classes: BTreeSet<_> = (0..6)
            .map(|k| pow((1593 << k) % p, (p - 1) / 6, p))
            .collect();
        assert_eq!(order, classes.len() as u64);
        *histogram.entry(order).or_insert(0usize) += 1;
    }
    for neg in [0, 3] {
        let mut occupancies = [0; 7];
        for a in 0i32..6 {
            for b in 0i32..6 {
                let values = [
                    2 * a + b,
                    2 * b + a,
                    neg + b - 3 * a,
                    neg + a - 3 * b,
                    2 * a - 3 * b,
                    2 * b - 3 * a,
                ];
                let classes: BTreeSet<_> = values.map(|x| x.rem_euclid(6)).into_iter().collect();
                occupancies[classes.len()] += 1;
            }
        }
        assert_eq!(occupancies, [0, 1, 5, 12, 6, 12, 0]);
    }
    assert_eq!(max_seen, 5);
    println!("ordinary affine-point parametrizations through p=251: {count}");
    println!("maximum sextic coverage by six cross-ratio transforms: {max_seen}");
    println!("geometric catalog twist counts on split primes through 1000000: {histogram:?}");
}
