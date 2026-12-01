use std::collections::HashMap;

pub type Model = Cached<630, 1>;
type Feature = (i16, i16, bool, usize);

#[derive(Default)]
struct Cell {
    outcomes: Vec<(u128, usize)>,
    squares: Vec<u64>,
    extra: Vec<u64>,
}
pub struct Training {
    cells: Vec<Cell>,
    global: HashMap<Feature, (u64, u64)>,
}
fn feat(row: Plan, slot: usize) -> Feature {
    (row.a, row.c, row.fixed, (slot % BINS) / 4)
}
fn slot(n: u64) -> usize {
    n as usize % 630 * BINS + ((n >> (n.ilog2() - 4)) & 15) as usize
}

fn witness(n: i64, p: i64, q: i64, plan: Plan) -> bool {
    let a = i64::from(plan.a);
    let c = i64::from(plan.c);
    let w = 64 - n.leading_zeros();
    let u = (1i64 << (w / 2)) - 1;
    let l = (n + u - 1) / u;
    let h = if plan.fixed { n.isqrt() } else { u };
    let mut lo = End::new(n, l).eval(a, c).1.min(End::new(n, h).eval(a, c).1);
    let hi = End::new(n, l).eval(a, c).0.max(End::new(n, h).eval(a, c).0);
    if c > 0 && a * l * l <= c * n && c * n <= a * h * h {
        let v = 4 * a * c * n;
        let t = v.isqrt();
        lo = t + i64::from(t * t != v);
    }
    let modulus = 630 * 630;
    let z = (i64::from(plan.aj) + i64::from(plan.ci) * (n % modulus)) % modulus;
    let k = a * c;
    for d in 1..=k.abs().isqrt() {
        if k % d == 0 {
            for r in [d, -d, k / d, -k / d] {
                let s = r * p + (k / r) * q;
                if lo <= s && s <= hi && (s - z) % modulus == 0 {
                    // The actual collector tests (s²-4ACN)/m² for a square.
                    // A perfect discriminant with sqrt not divisible by m is excluded.
                    let y = r * p - (k / r) * q;
                    if y % 630 == 0 {
                        return true;
                    }
                }
            }
        }
    }
    false
}

impl Cached<630, 1> {
    fn incidence(&mut self, n: u64, p: u64, q: u64, audit: bool) -> (u128, usize, Vec<usize>) {
        let cell = slot(n);
        let rows = std::mem::take(&mut self.plans[cell]);
        assert!(!rows.is_empty() && rows.len() <= 128);
        self.plans[cell].reserve(1);
        let assigned = (p % 630).min(q % 630);
        let mut own = None;
        let mut mask = 0;
        let mut squares = Vec::with_capacity(rows.len());
        for (i, &r) in rows.iter().enumerate() {
            self.plans[cell].push(r);
            let (f, st) = self.solve(n, true);
            self.plans[cell].pop();
            squares.push(st.squares);
            if let Some(d) = f {
                assert!(d == p || d == q);
                mask |= 1u128 << i;
            }
            if i64::from(r.aj) / i64::from(r.a) == assigned as i64 {
                own = Some(i);
            }
            if audit {
                assert_eq!(f.is_some(), witness(n as i64, p as i64, q as i64, r));
            }
        }
        self.plans[cell] = rows;
        let own = own.unwrap();
        assert_ne!(mask & (1u128 << own), 0);
        (mask, own, squares)
    }
    pub fn held_incidence(&mut self, n: u64, p: u64, q: u64, audit: bool) -> (u128, usize, usize) {
        let (mask, own, _) = self.incidence(n, p, q, audit);
        (mask, own, self.plans[slot(n)].len())
    }
    pub fn restore_order(&mut self, bytes: &[u8]) -> usize {
        let mut start = 0;
        for row in &mut self.plans {
            let end = start + row.len();
            let original = row.clone();
            let mut seen = 0u128;
            for (r, &id) in row.iter_mut().zip(&bytes[start..end]) {
                assert_eq!(seen & (1 << id), 0);
                seen |= 1 << id;
                *r = original[usize::from(id)];
            }
            start = end;
        }
        start
    }
}
impl Training {
    pub fn new(t: &Model) -> Self {
        Self {
            cells: t
                .plans
                .iter()
                .map(|r| Cell {
                    outcomes: Vec::new(),
                    squares: vec![0; r.len()],
                    extra: vec![0; r.len()],
                })
                .collect(),
            global: HashMap::new(),
        }
    }
    pub fn observe(&mut self, t: &mut Model, n: u64, p: u64, q: u64) {
        let (mask, own, squares) = t.incidence(n, p, q, false);
        let key = slot(n);
        let cell = &mut self.cells[key];
        cell.outcomes.push((mask, own));
        for (i, sq) in squares.into_iter().enumerate() {
            let pos = u64::from(i != own && mask & (1u128 << i) != 0);
            cell.extra[i] += pos;
            cell.squares[i] += sq as u64;
            let g = self.global.entry(feat(t.plans[key][i], key)).or_default();
            g.0 += pos;
            g.1 += 1;
        }
    }
    pub fn orders(&self, t: &Model) -> [Vec<u8>; 2] {
        let mut cheap = Vec::new();
        let mut learned = Vec::new();
        for (idx, plans) in t.plans.iter().enumerate() {
            let cell = &self.cells[idx];
            let size = cell.outcomes.len() as f64;
            let mut local: HashMap<Feature, (u64, u64)> = HashMap::new();
            for (i, &r) in plans.iter().enumerate() {
                let slot = local.entry(feat(r, idx)).or_default();
                slot.0 += cell.extra[i];
                slot.1 += cell.outcomes.len() as u64;
            }
            let weights: Vec<_> = plans
                .iter()
                .enumerate()
                .map(|(i, &r)| {
                    let f = feat(r, idx);
                    let g = self.global.get(&f).copied().unwrap_or_default();
                    let l = local[&f];
                    let prior = (g.0 - l.0) as f64 / (g.1 - l.1).max(1) as f64;
                    let resistance = 8.0 + cell.squares[i] as f64 / size.max(1.0);
                    let mass = if r.fixed { 1.0 } else { 2.0 } / 144.0;
                    (mass, resistance, prior)
                })
                .collect();
            let mut order: Vec<_> = (0..plans.len()).collect();
            order.sort_by(|&a, &b| {
                let wa = weights[a];
                let wb = weights[b];
                (wb.0 / wb.1).total_cmp(&(wa.0 / wa.1)).then(a.cmp(&b))
            });
            cheap.extend(order.iter().map(|&i| i as u8));
            let mut remaining = cell.outcomes.clone();
            let mut used = 0u128;
            for _ in 0..plans.len() {
                let mut counts = vec![0; plans.len()];
                for &(mask, own) in &remaining {
                    let mut other = mask & !(1u128 << own);
                    while other != 0 {
                        let i = other.trailing_zeros() as usize;
                        counts[i] += 1;
                        other &= other - 1;
                    }
                }
                let fraction = if size > 0.0 {
                    remaining.len() as f64 / size
                } else {
                    1.0
                };
                let score = |i: usize| {
                    let (mass, resistance, prior) = weights[i];
                    // Retain the public cost order if the empirical cover has exhausted its rows.
                    let inc = if fraction > 0.0 {
                        mass * fraction + (counts[i] as f64 + 64. * prior * fraction) / (size + 64.)
                    } else {
                        mass + prior
                    };
                    inc / resistance
                };
                let best = order
                    .iter()
                    .copied()
                    .filter(|&i| used & (1u128 << i) == 0)
                    .max_by(|&a, &b| score(a).total_cmp(&score(b)).then_with(|| b.cmp(&a)))
                    .unwrap();
                learned.push(best as u8);
                used |= 1u128 << best;
                remaining.retain(|&(mask, _)| mask & (1u128 << best) == 0);
            }
        }
        [cheap, learned]
    }
}
