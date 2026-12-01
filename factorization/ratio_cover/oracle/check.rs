// Finite, offline coverage of predeclared square tests. No timing inputs.
use std::collections::HashSet;

const K: usize = 8192;
const DEPTH: usize = 4;
const MODEL: usize = 2048;
const PANEL: usize = 256;
const BUDGETS: [usize; 2] = [128, 512];

struct Stream(u64);
impl Stream {
    fn word(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }
}

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b > 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn prime(n: u64) -> bool {
    n >= 2 && (n == 2 || (n % 2 == 1 && (3..=n.isqrt()).step_by(2).all(|i| n % i != 0)))
}

fn samples(width: u32, seed: u64, count: usize, primes: bool) -> Vec<(u64, u64)> {
    let mut rng = Stream(seed ^ width as u64);
    let half = 1u64 << (width / 2 - 1);
    let mut seen = HashSet::new();
    let mut out = Vec::new();
    let mut draw = || loop {
        let n = half | rng.word() & (half - 1) | 1;
        if gcd(n, 1155) == 1 && (!primes || prime(n)) {
            break n;
        }
    };
    while out.len() < count {
        let (p, q) = (draw(), draw());
        if p != q && p * q >= 1u64 << (width - 1) && seen.insert(p * q) {
            out.push((p.min(q), p.max(q)));
        }
    }
    out
}

struct Wheel {
    admitted: Vec<Vec<bool>>,
    backward: Vec<Vec<[u16; DEPTH]>>,
}

impl Wheel {
    fn new() -> Self {
        let mut squares = [false; 256];
        for x in 0..256 {
            squares[x * x % 256] = true;
        }
        let admitted: Vec<Vec<bool>> = (0..64)
            .map(|kn| {
                (0..256usize)
                    .map(|s| (kn % 2 == 1 || s % 2 == 1) && squares[(s * s + 256 - 4 * kn) % 256])
                    .collect()
            })
            .collect();
        let mut backward = vec![vec![[0; DEPTH]; 256]; 64];
        for kn in 0..64 {
            for s in 0..256usize {
                if !admitted[kn][s] {
                    continue;
                }
                let mut d = 0;
                for rank in 0..DEPTH {
                    loop {
                        d += 1;
                        if admitted[kn][(s + DEPTH * 256 - d) % 256] {
                            break;
                        }
                    }
                    backward[kn][s][rank] = d as u16;
                }
            }
        }
        Self { admitted, backward }
    }

    // For a guaranteed square sum U+V, its admitted rank is the first
    // predecessor strictly below 2 sqrt(kN), using exact integer products.
    fn rank(&self, s: u64, difference: u64, kn: usize) -> Option<usize> {
        if !self.admitted[kn][s as usize % 256] {
            return None;
        }
        let square = u128::from(difference) * u128::from(difference);
        self.backward[kn][s as usize % 256].iter().position(|&gap| {
            let d = u64::from(gap);
            d >= s || square < u128::from(d) * u128::from(2 * s - d)
        })
    }
}

struct Catalog {
    pairs: Vec<(usize, u64, u64)>,
    wheel: Wheel,
}

impl Catalog {
    fn new() -> Self {
        let mut pairs = Vec::new();
        for a in 1..=K.isqrt() {
            for b in a..=K / a {
                pairs.push((a * b, a as u64, b as u64));
            }
        }
        Self {
            pairs,
            wheel: Wheel::new(),
        }
    }

    fn hits(&self, p: u64, q: u64, limit: usize, prune: bool) -> Vec<usize> {
        let n_mod = (p * q % 64) as usize;
        let mut out = Vec::new();
        for &(k, a, b) in &self.pairs {
            if k > limit || (prune && b >= 4 * a) {
                continue;
            }
            let kn = k * n_mod % 64;
            for (u, v) in [(a * q, b * p), (a * p, b * q)] {
                if let Some(rank) = self.wheel.rank(u + v, u.abs_diff(v), kn) {
                    out.push((k - 1) * DEPTH + rank);
                }
            }
        }
        out.sort_unstable();
        out.dedup();
        out
    }

    // Exact earliest nontrivial admissible sum at a given k, with no depth cap.
    fn earliest(&self, p: u64, q: u64, k: usize) -> Option<u64> {
        let kn = (k * (p * q % 64) as usize) % 64;
        self.pairs
            .iter()
            .filter(|(key, _, _)| *key == k)
            .flat_map(|&(_, a, b)| [a * p + b * q, a * q + b * p])
            .filter(|&s| self.wheel.admitted[kn][s as usize % 256])
            .min()
    }

    fn first_direct(&self, p: u64, q: u64, max_k: usize) -> Vec<usize> {
        let n = p * q;
        let mut out = Vec::new();
        for k in 1..=max_k {
            let w = 4 * k as u128 * u128::from(n);
            let floor = w.isqrt();
            let mut s = (floor + u128::from(floor * floor < w)) as u64;
            let kn = (k * (n % 64) as usize) % 64;
            let mut tested = 0;
            while tested < DEPTH {
                if self.wheel.admitted[kn][s as usize % 256] {
                    let delta = u128::from(s) * u128::from(s) - w;
                    let y = delta.isqrt();
                    if y * y == delta {
                        let d = gcd(s - y as u64, n);
                        if d > 1 && d < n {
                            out.push((k - 1) * DEPTH + tested);
                        }
                    }
                    tested += 1;
                }
                s += 1;
            }
        }
        out
    }
}

struct Incidence {
    rows: Vec<Vec<usize>>,
    columns: Vec<Vec<usize>>,
}

impl Incidence {
    fn new(catalog: &Catalog, points: &[(u64, u64)]) -> Self {
        let mut columns = vec![Vec::new(); K * DEPTH];
        let mut rows = Vec::new();
        for (i, &(p, q)) in points.iter().enumerate() {
            assert!(p >= 32768 && q < 2 * p);
            let hits = catalog.hits(p, q, K, true);
            for &c in &hits {
                columns[c].push(i);
            }
            rows.push(hits);
        }
        Self { rows, columns }
    }

    fn hits(&self, menu: &[usize]) -> usize {
        let mut seen = vec![false; self.rows.len()];
        for &c in menu {
            for &i in &self.columns[c] {
                seen[i] = true;
            }
        }
        seen.into_iter().filter(|&s| s).count()
    }

    fn greedy(&self, depth: usize, budget: usize) -> Vec<usize> {
        let mut scores: Vec<_> = self.columns.iter().map(|v| v.len() as isize).collect();
        for (c, v) in scores.iter_mut().enumerate() {
            if c % DEPTH >= depth {
                *v = -1;
            }
        }
        let mut seen = vec![false; self.rows.len()];
        let mut menu = Vec::new();
        for _ in 0..budget {
            let c = scores
                .iter()
                .enumerate()
                .max_by_key(|&(i, s)| (*s, usize::MAX - i))
                .unwrap()
                .0;
            assert!(scores[c] >= 0);
            menu.push(c);
            for &i in &self.columns[c] {
                if !std::mem::replace(&mut seen[i], true) {
                    for &j in &self.rows[i] {
                        scores[j] -= 1;
                    }
                }
            }
            scores[c] = -1;
        }
        menu
    }

    // For any nonnegative weights w_i <= scale, unions of B columns cover at
    // most floor((sum_i(scale-w_i) + sum of largest B column weights)/scale).
    fn bound(&self, depth: usize, budget: usize) -> (usize, usize) {
        let eligible: Vec<_> = self
            .columns
            .iter()
            .enumerate()
            .filter(|(c, v)| c % DEPTH < depth && !v.is_empty())
            .map(|(_, v)| v)
            .collect();
        let covered = self
            .rows
            .iter()
            .filter(|row| row.iter().any(|&c| c % DEPTH < depth))
            .count();
        let mut best = covered;
        let scale = 1024i32;
        let mut weights = vec![scale; self.rows.len()];
        let mut top: Vec<_> = eligible
            .iter()
            .enumerate()
            .map(|(j, _)| (0i32, j))
            .collect();
        for step in 0..80 {
            for value in &mut top {
                value.0 = eligible[value.1].iter().map(|&r| weights[r]).sum();
            }
            top.sort_unstable_by(|a, b| b.cmp(a));
            let mut multiplicity = vec![0i32; self.rows.len()];
            let mut objective: i64 = weights.iter().map(|&w| (scale - w) as i64).sum();
            for &(value, j) in top.iter().take(budget) {
                objective += i64::from(value);
                for &i in eligible[j] {
                    multiplicity[i] += 1;
                }
            }
            best = best.min((objective / i64::from(scale)) as usize);
            let rate = (256 / (step + 1i32).isqrt()).max(1);
            for (w, count) in weights.iter_mut().zip(multiplicity) {
                *w = (*w - rate * (count - 1)).clamp(0, scale);
            }
        }
        (covered, best)
    }
}

fn check(catalog: &Catalog) {
    let mut count = 0;
    for p in (11..=109).filter(|&p| prime(p)) {
        for q in (p + 2..=(p + 50)).filter(|&q| prime(q)) {
            let limit = (p - 1).min(48) as usize;
            assert_eq!(
                catalog.hits(p, q, limit, false),
                catalog.first_direct(p, q, limit)
            );
            for k in 1..=limit {
                let s = catalog.earliest(p, q, k).unwrap();
                let delta = u128::from(s) * u128::from(s) - 4 * k as u128 * u128::from(p * q);
                let y = delta.isqrt();
                assert_eq!(y * y, delta);
                assert!([p, q].contains(&gcd(s - y as u64, p * q)));
            }
            count += 1;
        }
    }
    eprintln!("small_pairs_direct_checked={count}");
}

fn main() {
    let cat = Catalog::new();
    let mode = std::env::args().nth(1);
    if mode.as_deref() == Some("menus") {
        println!("bits\tmultipliers_in_test_order");
        for width in [32, 40, 48, 56, 60] {
            let model = Incidence::new(&cat, &samples(width, 0xb58d421ed32675a1, MODEL, false));
            let menu = model.greedy(1, 512);
            let words: Vec<_> = menu.iter().map(|c| (1 + c / DEPTH).to_string()).collect();
            println!("{width}\t{}", words.join(","));
        }
        return;
    }
    if mode.as_deref() == Some("prefix") {
        println!("bits\tpanel\tmenu\tbudget\thits\tsum_queries_including_misses\tp50_queries\tp90_queries");
        for width in [32, 40, 48, 56, 60] {
            let model = Incidence::new(&cat, &samples(width, 0xb58d421ed32675a1, MODEL, false));
            let menu = model.greedy(1, 512);
            let sequential: Vec<_> = (0..512).map(|k| k * DEPTH).collect();
            for (panel, seed) in [("one", 0xe3779b975c8d6143), ("two", 0x2c8bf3f72da51e09)] {
                let obs = Incidence::new(&cat, &samples(width, seed, PANEL, true));
                for (name, seq) in [("linear", &sequential), ("greedy", &menu)] {
                    for budget in BUDGETS {
                        let mut costs = vec![budget; PANEL];
                        let mut hits = vec![false; PANEL];
                        for (pos, &c) in seq[..budget].iter().enumerate() {
                            for &i in &obs.columns[c] {
                                costs[i] = costs[i].min(pos + 1);
                                hits[i] = true;
                            }
                        }
                        costs.sort_unstable();
                        println!(
                            "{width}\t{panel}\t{name}\t{budget}\t{}\t{}\t{}\t{}",
                            hits.iter().filter(|&&v| v).count(),
                            costs.iter().sum::<usize>(),
                            costs[127],
                            costs[230]
                        );
                    }
                }
            }
        }
        return;
    }
    check(&cat);
    println!("bits\tpanel\tdepth\tbudget\tlinear\ttop_model_individual\tmodel_greedy\thindsight_feasible\thindsight_upper\tunion");
    for width in [32, 40, 48, 56, 60] {
        let model = Incidence::new(&cat, &samples(width, 0xb58d421ed32675a1, MODEL, false));
        let menus: Vec<_> = [1, 4]
            .iter()
            .map(|&depth| {
                let mut freq: Vec<_> = (0..K * DEPTH).filter(|c| c % DEPTH < depth).collect();
                freq.sort_unstable_by_key(|&c| (usize::MAX - model.columns[c].len(), c));
                (depth, model.greedy(depth, 512), freq)
            })
            .collect();
        let mut product_set = HashSet::new();
        for (panel, seed) in [("one", 0xe3779b975c8d6143), ("two", 0x2c8bf3f72da51e09)] {
            let points = samples(width, seed, PANEL, true);
            for &(p, q) in &points {
                assert!(product_set.insert(p * q));
            }
            for &(p, q) in &points[..2] {
                assert_eq!(cat.hits(p, q, K, true), cat.first_direct(p, q, K));
            }
            let obs = Incidence::new(&cat, &points);
            for (depth, greedy, freq) in &menus {
                let empirical = obs.greedy(*depth, 512);
                for budget in BUDGETS {
                    let linear: Vec<_> =
                        (0..budget).map(|i| i / depth * DEPTH + i % depth).collect();
                    let feasible = obs.hits(&empirical[..budget]);
                    let (union, upper) = obs.bound(*depth, budget);
                    assert!(feasible <= upper);
                    println!("{width}\t{panel}\t{depth}\t{budget}\t{}\t{}\t{}\t{feasible}\t{upper}\t{union}",
                        obs.hits(&linear),obs.hits(&freq[..budget]),obs.hits(&greedy[..budget]));
                }
            }
        }
    }
}
