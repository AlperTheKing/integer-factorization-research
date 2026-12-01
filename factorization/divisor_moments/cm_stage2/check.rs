use std::collections::HashSet;

type Point = Option<(u64, u64)>;

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn prime(n: u64) -> bool {
    n >= 2 && (2..).take_while(|i| i * i <= n).all(|i| n % i != 0)
}

fn cube(x: u64, m: u64) -> u64 {
    (x * x % m) * x % m
}

struct Field {
    p: u64,
    inv: Vec<u64>,
    zeta: Option<u64>,
}

impl Field {
    fn new(p: u64) -> Self {
        let mut inv = vec![0; p as usize];
        inv[1] = 1;
        for i in 2..p {
            inv[i as usize] = p - (p / i) * inv[(p % i) as usize] % p;
        }
        Self {
            p,
            inv,
            zeta: (2..p).find(|&z| cube(z, p) == 1),
        }
    }

    fn add(&self, u: Point, v: Point) -> Point {
        let (Some((x, y)), Some((a, b))) = (u, v) else {
            return u.or(v);
        };
        let p = self.p;
        if x == a && (y + b) % p == 0 {
            return None;
        }
        let (num, den) = if x == a {
            (3 * x * x, 2 * y % p)
        } else {
            (p + y - b, (p + x - a) % p)
        };
        let slope = num * self.inv[den as usize] % p;
        let x3 = (slope * slope + 2 * p - x - a) % p;
        Some((x3, (slope * (p + x - x3) + p - y) % p))
    }

    fn orbit(&self, generator: Point) -> Vec<Point> {
        let mut points = vec![None];
        let mut pt = generator;
        while pt.is_some() {
            points.push(pt);
            pt = self.add(pt, generator);
        }
        points
    }
}

#[derive(Default)]
struct Counts {
    curves: u64,
    prime_lines: u64,
    stable_lines: u64,
    ratios: u64,
    new_geometric: u64,
    missed_scalar: u64,
    composite_profiles: u64,
    arbitrary_pairs: u64,
}

fn check_curve(field: &Field, coeff: u64, stats: &mut Counts) {
    let p = field.p;
    let mut points = Vec::new();
    for x in 0..p {
        for y in 0..p {
            if y * y % p == (cube(x, p) + coeff) % p {
                points.push((x, y));
            }
        }
    }
    stats.curves += 1;
    let card = 1 + points.len() as u64;
    if p % 3 == 2 {
        assert_eq!(card, p + 1);
    }
    let mut done = HashSet::new();
    for &q in &points {
        if done.contains(&q) {
            continue;
        }
        let multiples = field.orbit(Some(q));
        let h = multiples.len() as u64;
        assert_eq!(card % h, 0);
        for i in 1..h {
            if gcd(i, h) == 1 {
                done.insert(multiples[i as usize].unwrap());
            }
        }
        let stable = field
            .zeta
            .is_some_and(|z| multiples.contains(&Some((z * q.0 % p, q.1))));
        let abscissae: Vec<_> = multiples.iter().map(|pt| pt.map(|(x, _)| x)).collect();
        let folds: Vec<_> = abscissae.iter().map(|x| x.map(|v| cube(v, p))).collect();
        let rprime = prime(h) && h > 3;
        if rprime {
            stats.prime_lines += 1;
            stats.stable_lines += u64::from(stable);
            if field.zeta.is_some() && card % (h * h) != 0 {
                assert!(stable);
            }
        }
        let mut folded_units = 0;
        let mut cubic_units = 0;
        for t in 0..h {
            let linear = abscissae[t as usize] == abscissae[1];
            let folded = folds[t as usize] == folds[1];
            let cubic = abscissae[cube(t, h) as usize] == abscissae[1];
            assert!(!folded || cubic);
            if rprime {
                assert_eq!(folded, if stable { cubic } else { linear });
                if h % 3 == 2 {
                    assert_eq!(cubic, linear);
                }
                stats.ratios += 1;
                stats.new_geometric += u64::from(folded && !linear);
                stats.missed_scalar += u64::from(cubic && !folded);
            }
            if gcd(t, h) == 1 {
                folded_units += u64::from(folded);
                cubic_units += u64::from(cubic);
            }
        }
        if stable && h > 1 && gcd(h, 6) == 1 {
            let factors = (2..=h).filter(|&r| prime(r) && h % r == 0).count();
            assert_eq!(folded_units, 6);
            assert_eq!(cubic_units, 2 * 3u64.pow(factors as u32));
            if !rprime {
                stats.composite_profiles += 1;
            }
        }
        if p <= 23 {
            for a in 0..h {
                for b in 0..h {
                    if folds[a as usize] == folds[b as usize] {
                        assert_eq!(
                            abscissae[cube(a, h) as usize],
                            abscissae[cube(b, h) as usize]
                        );
                    }
                    stats.arbitrary_pairs += 1;
                }
            }
        }
    }
}

fn example(
    p: u64,
    coeff: u64,
    q: (u64, u64),
    a: u64,
    h: u64,
    expected: (u64, u64),
    folded: bool,
    stable: bool,
) {
    let field = Field::new(p);
    assert_eq!(q.1 * q.1 % p, (cube(q.0, p) + coeff) % p);
    let pts = field.orbit(Some(q));
    assert_eq!(pts.len() as u64, h);
    assert_eq!(pts[a as usize], Some(expected));
    assert_eq!(cube(expected.0, p) == cube(q.0, p), folded);
    assert_ne!(expected.0, q.0);
    assert_eq!(pts[cube(a, h) as usize].unwrap().0, q.0);
    assert_eq!(
        field
            .zeta
            .is_some_and(|z| pts.contains(&Some((z * q.0 % p, q.1)))),
        stable
    );
    println!(
        "p={p} B={coeff} Q={q:?} h={h} index={a} aQ={expected:?} stable={stable} folded={folded}"
    );
}

fn stage_exponent_mod(h: u64) -> u64 {
    (2..=64).filter(|&l| prime(l)).fold(1, |m, l| {
        let mut power = l;
        while power * l <= 64 {
            power *= l;
        }
        m * power % h
    })
}

fn wheel_witness() {
    let primes = [1669, 1627];
    let mut products = [[1u64; 2]; 2];
    for (i, p) in primes.into_iter().enumerate() {
        let field = Field::new(p);
        let q = Some((2, 1));
        let pts = field.orbit(q);
        let h = pts.len() as u64;
        assert_eq!(h, [1663, 1597][i]);
        let mut squares = vec![0u64; p as usize];
        for y in 0..p {
            squares[(y * y % p) as usize] += 1;
        }
        let card = 1
            + (0..p)
                .map(|x| squares[((cube(x, p) + p - 7) % p) as usize])
                .sum::<u64>();
        assert_eq!(card, h);
        let m = stage_exponent_mod(h);
        assert_ne!(m, 0);
        let x = |k| pts[(m * k % h) as usize].unwrap().0;
        let mut folded_hits = vec![];
        for a in (60..=1530).step_by(30) {
            for b in [1, 7, 11, 13] {
                let (u, v) = (x(a), x(b));
                let linear = (u + p - v) % p;
                let folded = (cube(u, p) + p - cube(v, p)) % p;
                assert_ne!(linear, 0);
                if folded == 0 {
                    folded_hits.push((a, b));
                }
                products[i][0] = products[i][0] * linear % p;
                products[i][1] = products[i][1] * folded % p;
            }
        }
        if i == 0 {
            assert_eq!(folded_hits, [(570, 7)]);
        } else {
            assert!(folded_hits.is_empty());
        }
    }
    let [p, q] = primes;
    let inv = Field::new(q).inv[(p % q) as usize];
    let crt = |arm: usize| {
        let (a, b) = (products[0][arm], products[1][arm]);
        a + p * ((b + q - a % q) * inv % q)
    };
    let (linear, folded) = (gcd(crt(0), p * q), gcd(crt(1), p * q));
    assert_eq!((linear, folded), (1, 1669));
    println!(
        "wheel N={} pairs=200 linear_gcd={linear} cubic_coordinate_gcd={folded}",
        p * q
    );
}

fn main() {
    let mut c = Counts::default();
    for p in (5..=109).filter(|&p| prime(p)) {
        let field = Field::new(p);
        for b in 1..p {
            check_curve(&field, b, &mut c);
        }
    }
    println!("curves={} prime_lines={} stable_lines={} prime_ratio_tests={} extra_folded_ratios={} cubic_only_ratios={} stable_composite_profiles={} arbitrary_pair_tests={}",c.curves,c.prime_lines,c.stable_lines,c.ratios,c.new_geometric,c.missed_scalar,c.composite_profiles,c.arbitrary_pairs);
    example(73, 13, (4, 2), 30, 67, (32, 71), true, true);
    example(41, 1, (7, 4), 2, 7, (36, 32), false, false);
    example(43, 3, (1, 2), 2, 7, (12, 22), false, false);
    example(73, 5, (1, 15), 12, 91, (32, 54), false, true);
    wheel_witness();
}
