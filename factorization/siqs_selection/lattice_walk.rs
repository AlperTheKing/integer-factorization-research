// Exact positive-norm lattice neighbours for a small fixed search height.
use std::collections::BTreeMap;
use std::hint::black_box;
use std::io::{self, BufRead};
use std::time::Instant;

const HEIGHT: usize = 4;

struct Stream {
    d: i128,
    floor: [i64; HEIGHT],
}

impl Stream {
    fn new(d: i128) -> Self {
        assert!(d > 0);
        // The direct control and the square-root setup both use exact i128.
        let mut floor = [0; HEIGHT];
        for (i, coordinate) in floor.iter_mut().enumerate() {
            let y = (i + 1) as i128;
            let norm = d
                .checked_mul(y * y)
                .expect("discriminant outside the checked range");
            *coordinate = i64::try_from(norm.isqrt()).unwrap();
        }
        Self { d, floor }
    }

    fn validate(&self, r: i64, root: i64) {
        assert!(r > 1 && root >= 0 && root < r);
        assert!((i128::from(root).pow(2) - self.d) % i128::from(r) == 0);
        // Bounds all word-size intermediates in walk(), including the upper neighbour.
        assert!(
            16 * ((HEIGHT + 1) as i128) * (i128::from(self.floor[0]) + i128::from(r) + 2)
                <= i128::from(i64::MAX)
        );
    }
}

type Pair = (i64, i64, i64); // lower x, signed quotient at x, signed quotient at x+r

fn direct(s: &Stream, r: i64, root: i64, mut take: impl FnMut(Pair)) {
    for (i, &target) in s.floor.iter().enumerate() {
        let y = (i + 1) as i64;
        let x = target - (target - root * y).rem_euclid(r);
        let q = ((i128::from(x).pow(2) - s.d * i128::from(y).pow(2)) / i128::from(r)) as i64;
        take((x, q, q + 2 * x + r));
    }
}

fn walk(s: &Stream, r: i64, root: i64, mut take: impl FnMut(Pair)) {
    let a = s.floor[0] - (s.floor[0] - root).rem_euclid(r);
    let c = ((i128::from(a).pow(2) - s.d) / i128::from(r)) as i64;
    let (mut x, mut q, mut e) = (a, c, c);
    take((x, q, q + 2 * x + r));
    for &target in &s.floor[1..] {
        x += a;
        q += 2 * e + c;
        e += c;
        if x + r <= target {
            q += 2 * x + r;
            x += r;
            e += a;
        }
        take((x, q, q + 2 * x + r));
    }
}

fn main() {
    let mut args = std::env::args().skip(1);
    let mode = args.next().expect("direct, walk or verify");
    let repeats: usize = args.next().unwrap_or_else(|| "1".into()).parse().unwrap();
    assert!(matches!(mode.as_str(), "direct" | "walk" | "verify") && repeats > 0);
    let mut table: BTreeMap<i128, Vec<(i64, i64)>> = BTreeMap::new();
    for l in io::stdin().lock().lines() {
        let line = l.unwrap();
        let mut fields = line.split_ascii_whitespace();
        let d: i128 = fields.next().unwrap().parse().unwrap();
        let r: i64 = fields.next().unwrap().parse().unwrap();
        let u: i64 = fields.next().unwrap().parse().unwrap();
        assert!(fields.next().is_none());
        table
            .entry(d)
            .or_default()
            .extend([(r, u), (r, (-u).rem_euclid(r))]);
    }
    assert!(!table.is_empty());
    let groups: Vec<_> = table
        .into_iter()
        .map(|(d, roots)| {
            let stream = Stream::new(d);
            for &(r, u) in &roots {
                stream.validate(r, u);
            }
            (stream, roots)
        })
        .collect();
    let mut checksum = 0_u64;
    let mut points = 0_u64;
    let begin = Instant::now();
    for _ in 0..repeats {
        for (s, roots) in &groups {
            for &(r, u) in roots {
                let (r, u) = black_box((r, u));
                let mut add = |(x, q, above): Pair| {
                    checksum = checksum.wrapping_add(
                        x as u64 ^ (q as u64).rotate_left(9) ^ (above as u64).rotate_left(19),
                    );
                    points += 2;
                };
                match mode.as_str() {
                    "direct" => direct(s, r, u, &mut add),
                    "walk" => walk(s, r, u, &mut add),
                    _ => {
                        let mut control = Vec::with_capacity(HEIGHT);
                        let mut values = Vec::with_capacity(HEIGHT);
                        direct(s, r, u, |z| control.push(z));
                        walk(s, r, u, |z| values.push(z));
                        assert_eq!(values, control);
                        for (i, &(x, q, q2)) in values.iter().enumerate() {
                            let y = (i + 1) as i128;
                            assert!(x <= s.floor[i] && x + r > s.floor[i]);
                            for (z, h) in [(x, q), (x + r, q2)] {
                                assert_eq!((i128::from(z) - i128::from(u) * y) % i128::from(r), 0);
                                assert_eq!(
                                    i128::from(z).pow(2) - s.d * y * y,
                                    i128::from(r) * i128::from(h)
                                );
                            }
                            add((x, q, q2));
                        }
                    }
                }
            }
        }
    }
    println!(
        "{} {} {} {}",
        mode,
        points,
        checksum,
        begin.elapsed().as_nanos()
    );
}
