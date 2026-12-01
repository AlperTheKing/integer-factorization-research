// Independent oracle: explicit affine points and the chord and tangent group law.
use super::{BABIES, BOUND, Histogram, histograms, prime, size};
use std::collections::{BTreeMap, BTreeSet, HashMap};
type P = Option<(i64, i64)>;

struct Field {
    p: i64,
    inverses: Vec<i64>,
}
impl Field {
    fn new(p: i64) -> Self {
        let mut inverses = vec![0; p as usize];
        inverses[1] = 1;
        for x in 2..p {
            inverses[x as usize] = p - (p / x) * inverses[(p % x) as usize] % p;
        }
        Self { p, inverses }
    }
    fn add(&self, a: P, b: P) -> P {
        let (Some((x, y)), Some((u, v))) = (a, b) else {
            return a.or(b);
        };
        let p = self.p;
        if x == u && (y + v) % p == 0 {
            return None;
        }
        let (num, den) = if x == u {
            (3 * x * x, (2 * y) % p)
        } else {
            (v - y, (u - x).rem_euclid(p))
        };
        let m = (num * self.inverses[den as usize]).rem_euclid(p);
        let xx = (m * m - x - u).rem_euclid(p);
        Some((xx, (m * (x - xx) - y).rem_euclid(p)))
    }
    fn times(&self, mut a: P, mut k: i64) -> P {
        let mut out = None;
        while k > 0 {
            if k % 2 != 0 {
                out = self.add(out, a);
            }
            a = self.add(a, a);
            k /= 2;
        }
        out
    }
    fn profile(&self, q: P) -> u128 {
        if q.is_none() {
            return (1 << 81) - 1;
        }
        let mut bits = 0;
        let cube = |v: P| v.map(|(x, _)| x * x % self.p * x % self.p);
        let baby = BABIES.map(|j| cube(self.times(q, j)));
        let step = self.times(q, 30);
        let mut point = None;
        for k in 0..20 {
            point = self.add(point, step);
            let giant = cube(point);
            for (i, b) in baby.iter().enumerate() {
                if *b == giant {
                    bits |= 1u128 << (4 * k + i);
                }
            }
        }
        bits
    }
    fn group(&self, b: i64) -> Histogram {
        let p = self.p;
        let mut roots = vec![vec![]; p as usize];
        for y in 0..p {
            roots[(y * y % p) as usize].push(y);
        }
        let mut pts = Vec::new();
        for x in 0..p {
            for &y in &roots[((x * x % p * x + b) % p) as usize] {
                pts.push(Some((x, y)));
            }
        }
        let full = pts.len() as i64 + 1;
        let mut m = 1;
        for r in (2..=BOUND).filter(|r| prime(*r)) {
            let mut e = r;
            while e * r <= BOUND {
                e *= r;
            }
            m = m * e % full;
        }
        let mut cache = HashMap::new();
        let mut hist = Histogram::new();
        for pt in pts {
            let q = self.times(pt, m);
            let mask = *cache.entry(q).or_insert_with(|| self.profile(q));
            *hist.entry(mask).or_default() += 1;
        }
        hist
    }
}

pub(super) fn run() {
    let mut totals = [0usize; 4];
    for p in (5..=503)
        .filter(|p| prime(*p))
        .chain([1009, 1013, 1669, 1627, 2003, 2011, 10009, 10007])
    {
        let field = Field::new(p);
        let mut expected = BTreeMap::<i64, Histogram>::new();
        for h in histograms(p) {
            assert!(expected.insert(size(&h), h).is_none());
        }
        let sixth: BTreeSet<_> = (1..p)
            .map(|u| {
                let v = u * u % p * u % p;
                v * v % p
            })
            .collect();
        let mut seen = BTreeSet::new();
        let mut matches = 0;
        for b in 1..p {
            if seen.contains(&b) {
                continue;
            }
            seen.extend(sixth.iter().map(|x| b * x % p));
            let actual = field.group(b);
            assert_eq!(
                Some(&actual),
                expected.get(&size(&actual)),
                "prime {p}, coefficient {b}"
            );
            totals[1] += 1;
            totals[2] += size(&actual) as usize;
            totals[3] += actual.len();
            matches += 1;
        }
        assert_eq!(matches, if p % 3 == 1 { 6 } else { 2 });
        totals[0] += 1;
    }
    println!(
        "primes={} twist_representatives={} affine_points={} distinct_profiles_summed={}",
        totals[0], totals[1], totals[2], totals[3]
    );
}
