use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::fs;

mod verify;

// a + b*w with w*w + w + 1 = 0. All inputs here have at most 31 bits.
#[derive(Copy, Clone, PartialEq, Eq, PartialOrd, Ord, Debug)]
struct Eis(i64, i64);
const ONE: Eis = Eis(1, 0);
const ZERO: Eis = Eis(0, 0);
const UNITS: [Eis; 6] = [
    ONE,
    Eis(-1, 0),
    Eis(0, 1),
    Eis(0, -1),
    Eis(-1, -1),
    Eis(1, 1),
];
impl Eis {
    fn sub(self, x: Self) -> Self {
        Self(self.0 - x.0, self.1 - x.1)
    }
    fn mul(self, x: Self) -> Self {
        Self(
            self.0 * x.0 - self.1 * x.1,
            self.0 * x.1 + self.1 * x.0 - self.1 * x.1,
        )
    }
    fn conj(self) -> Self {
        Self(self.0 - self.1, -self.1)
    }
    fn norm(self) -> i64 {
        self.mul(self.conj()).0
    }
    fn normalize(self) -> Self {
        UNITS
            .iter()
            .map(|e| self.mul(*e))
            .max_by_key(|v| (v.0, -v.1))
            .unwrap()
    }
    fn div_rem(self, x: Self) -> (Self, Self) {
        let num = self.mul(x.conj());
        let den = x.norm();
        let floor = Self(num.0.div_euclid(den), num.1.div_euclid(den));
        let mut best = (ZERO, self);
        for da in 0..=1 {
            for db in 0..=1 {
                let q = Self(floor.0 + da, floor.1 + db);
                let r = self.sub(q.mul(x));
                if r.norm() < best.1.norm() {
                    best = (q, r);
                }
            }
        }
        assert!(best.1.norm() < den);
        best
    }
    fn gcd(mut self, mut b: Self) -> Self {
        while b != ZERO {
            (self, b) = (b, self.div_rem(b).1);
        }
        self.normalize()
    }
    fn exact(self, b: Self) -> Self {
        let (q, r) = self.div_rem(b);
        assert_eq!(r, ZERO);
        q.normalize()
    }
    fn divides(self, x: Self) -> bool {
        let num = x.mul(self.conj());
        let n = self.norm();
        num.0 % n == 0 && num.1 % n == 0
    }
}

const BOUND: i64 = 47;
const BABIES: [i64; 4] = [1, 7, 11, 13];
fn prime(x: i64) -> bool {
    x >= 2 && (2..=x.isqrt()).all(|d| x % d != 0)
}

// Reduce by one stage-one prime power at a time so M never needs a word.
fn after_stage_one(mut h: Eis) -> Eis {
    for r in (2..=BOUND).filter(|r| prime(*r)) {
        let mut e = r;
        while e * r <= BOUND {
            e *= r;
        }
        h = h.exact(h.gcd(Eis(e, 0)));
    }
    h
}
fn frobenius(p: i64) -> Eis {
    for b in 1..=(4 * p / 3).isqrt() {
        let s = 4 * p - 3 * b * b;
        let t = s.isqrt();
        if t * t == s && (t + b) % 2 == 0 {
            let z = Eis((t + b) / 2, b);
            assert_eq!(z.norm(), p);
            return z;
        }
    }
    panic!("missing split-prime representation");
}

type Histogram = BTreeMap<u128, i64>;
fn add_hist(a: &mut Histogram, b: &Histogram) {
    for (&mask, &v) in b {
        *a.entry(mask).or_default() += v;
    }
}
fn size(a: &Histogram) -> i64 {
    a.values().sum()
}

#[derive(Copy, Clone)]
struct Ratio {
    numerator: i128,
    denominator: i128,
}
impl Ratio {
    fn value(self) -> f64 {
        self.numerator as f64 / self.denominator as f64
    }
    fn less(self, r: Self) -> bool {
        self.numerator * r.denominator < r.numerator * self.denominator
    }
}
fn separate(a: &Histogram, b: &Histogram) -> Ratio {
    let total = i128::from(size(a)) * i128::from(size(b));
    let equal: i128 = a
        .iter()
        .map(|(mask, &v)| i128::from(v) * i128::from(*b.get(mask).unwrap_or(&0)))
        .sum();
    Ratio {
        numerator: total - equal,
        denominator: total,
    }
}

fn curve_histogram(d: Eis, split: bool) -> Histogram {
    let h = after_stage_one(d);
    let card = |v: Eis| if split { v.norm() } else { v.norm().isqrt() };
    let mut generators = vec![ONE, h];
    let mut predicates = Vec::new();
    for k in 1..=20 {
        for j in BABIES {
            let units = if split { &UNITS[..] } else { &UNITS[..2] };
            let ds: BTreeSet<_> = units
                .iter()
                .map(|&w| h.gcd(Eis(30 * k, 0).sub(w.mul(Eis(j, 0)))))
                .collect();
            generators.extend(&ds);
            predicates.push(ds);
        }
    }
    let mut closed = BTreeSet::from([h]);
    for g in generators.into_iter().collect::<BTreeSet<_>>() {
        let more: Vec<_> = closed.iter().map(|&c| c.gcd(g)).collect();
        closed.extend(more);
    }
    let mut ideals: Vec<_> = closed.into_iter().collect();
    ideals.sort_by_key(|d| d.norm());
    let mut cells = Vec::new();
    let mut hist = Histogram::new();
    let multiplicity = card(d) / card(h);
    for v in ideals {
        let more_specific: i64 = cells
            .iter()
            .filter(|(e, _)| Eis::divides(*e, v))
            .map(|(_, c)| c)
            .sum();
        let count = card(v) - more_specific;
        assert!(count >= 0);
        cells.push((v, count));
        if count == 0 {
            continue;
        }
        let mut mask = u128::from(v == ONE) << 80;
        for (i, ds) in predicates.iter().enumerate() {
            if ds.iter().any(|&g| v.divides(g)) {
                mask |= 1u128 << i;
            }
        }
        let affine = count * multiplicity - i64::from(v == ONE);
        if affine != 0 {
            *hist.entry(mask).or_default() += affine;
        }
    }
    assert_eq!(size(&hist), card(d) - 1);
    hist
}

fn histograms(p: i64) -> Vec<Histogram> {
    assert!(p >= 5 && p < 1 << 30 && prime(p));
    if p % 3 == 2 {
        return vec![curve_histogram(Eis(p + 1, 0), false)];
    }
    let pi = frobenius(p);
    let v: Vec<_> = UNITS
        .iter()
        .map(|&e| curve_histogram(e.mul(pi).sub(ONE).normalize(), true))
        .collect();
    assert_eq!(v.iter().map(size).sum::<i64>(), 6 * p);
    v
}

fn combined(v: &[Histogram]) -> Histogram {
    let mut h = Histogram::new();
    for part in v {
        add_hist(&mut h, part);
    }
    h
}

fn main() {
    let arg = std::env::args()
        .nth(1)
        .expect("labels.tsv | --verify | --local p");
    if arg == "--verify" {
        verify::run();
        return;
    }
    if arg == "--local" {
        let p = std::env::args().nth(2).unwrap().parse().unwrap();
        println!("affine_points\tmask_hex\tfrequency");
        for h in histograms(p) {
            for (&m, &v) in &h {
                println!("{}\t{m:021x}\t{v}", size(&h));
            }
        }
        return;
    }
    let labels = fs::read_to_string(arg).unwrap();
    let mut cache = HashMap::new();
    println!(
        "bits\tn\tp\tq\tuniform_probability\toracle_probability\tleast_probability\tbest_p_affine_points\tbest_q_affine_points\tuniform_numerator\tuniform_denominator\toracle_numerator\toracle_denominator"
    );
    for row in labels.lines().skip(1) {
        let v: Vec<i64> = row.split('\t').map(|w| w.parse().unwrap()).collect();
        let (width, n, p, q) = (v[0], v[1], v[2], v[3]);
        assert_eq!(p * q, n);
        for r in [p, q] {
            cache.entry(r).or_insert_with(|| histograms(r));
        }
        let (a, b) = (&cache[&p], &cache[&q]);
        let uniform = separate(&combined(a), &combined(b));
        let mut best = separate(&a[0], &b[0]);
        let mut worst = best;
        let mut sizes = (size(&a[0]), size(&b[0]));
        for x in a {
            for y in b {
                let s = separate(x, y);
                if s.less(worst) {
                    worst = s;
                }
                if best.less(s) {
                    best = s;
                    sizes = (size(x), size(y));
                }
            }
        }
        assert!(
            worst.value() - 1e-15 <= uniform.value() && uniform.value() <= best.value() + 1e-15
        );
        println!(
            "{width}\t{n}\t{p}\t{q}\t{:.15}\t{:.15}\t{:.15}\t{}\t{}\t{}\t{}\t{}\t{}",
            uniform.value(),
            best.value(),
            worst.value(),
            sizes.0,
            sizes.1,
            uniform.numerator,
            uniform.denominator,
            best.numerator,
            best.denominator
        );
    }
}
