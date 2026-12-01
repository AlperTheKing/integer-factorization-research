// Globally valid row implications under the public factor range.
#[derive(Clone, Copy, Default)]
struct Mask([u64; 3]);
impl Mask {
    fn add(&mut self, i: usize) {
        self.0[i / 64] |= 1 << (i % 64);
    }
    fn has(self, i: usize) -> bool {
        self.0[i / 64] >> (i % 64) & 1 != 0
    }
    fn extra(self, seen: Self) -> u32 {
        (0..3).map(|k| (self.0[k] & !seen.0[k]).count_ones()).sum()
    }
    fn merge(&mut self, v: Self) {
        for k in 0..3 {
            self.0[k] |= v.0[k];
        }
    }
}
fn greedy(masks: &[Mask]) -> (Vec<u8>, usize) {
    let mut out = Vec::with_capacity(masks.len());
    let mut chosen = 0u128;
    let mut covered = Mask::default();
    let mut left = 144;
    while left > 0 {
        let (gain, idx) = masks
            .iter()
            .enumerate()
            .filter(|(i, _)| chosen & (1u128 << i) == 0)
            .map(|(i, m)| (m.extra(covered), std::cmp::Reverse(i)))
            .max()
            .unwrap();
        assert!(gain > 0);
        let i = idx.0;
        left -= gain;
        covered.merge(masks[i]);
        chosen |= 1 << i;
        out.push(i as u8);
    }
    let used = out.len();
    out.extend(
        (0..masks.len())
            .filter(|&i| chosen & (1u128 << i) == 0)
            .map(|i| i as u8),
    );
    (out, used)
}
pub struct Certificates {
    pub orders: [Vec<u8>; 2],
    masks: Vec<Vec<[Mask; 2]>>,
    pub prefixes: [usize; 2],
    pub total_rows: usize,
}
impl Cached<630, 1> {
    pub fn certificates(&self, bits: u32) -> Certificates {
        let m = 630i64;
        let step = m * m;
        let units: Vec<_> = (1..m)
            .filter(|&r| gcd(r as u64, m as u64) == 1)
            .map(|r| (r, inverse(r, step)))
            .collect();
        let mut index = [0usize; 630];
        for (i, &(r, _)) in units.iter().enumerate() {
            index[r as usize] = i;
        }
        let mut cert = Certificates {
            orders: [vec![], vec![]],
            masks: vec![vec![]; self.plans.len()],
            prefixes: [0; 2],
            total_rows: 0,
        };
        let u = (1i128 << (bits / 2)) - 1;
        for (slot, plans) in self.plans.iter().enumerate() {
            if !plans.is_empty() {
                let n0 = (slot / BINS) as i64;
                let bin = slot % BINS;
                let nmax = ((17 + bin as i128) << (bits - 5)) - 1;
                let mut local = Vec::with_capacity(plans.len());
                for row in plans {
                    let a = i64::from(row.a);
                    let c = i64::from(row.c);
                    let z = i64::from(row.aj) + n0 * i64::from(row.ci);
                    let mut masks = [Mask::default(); 2];
                    let prod = a * c;
                    for k in 1..=prod.abs().isqrt() {
                        if prod % k == 0 {
                            for d in [k, prod.abs() / k] {
                                let e = prod / d;
                                let (aa, dd) = (i128::from(a), i128::from(d));
                                let small = d == a
                                    || (!row.fixed && d > a && dd * dd * nmax <= aa * aa * u * u);
                                let large = !row.fixed
                                    && (d == a
                                        || (d < a
                                            && dd * dd * u * u * nmax
                                                >= aa * aa * (nmax + u).pow(2)));
                                if !small && !large {
                                    continue;
                                }
                                for (ix, &(r, ri)) in units.iter().enumerate() {
                                    if (d * r * r - e * n0) % m != 0
                                        || (e * ri - i64::from(row.ci)) % m != 0
                                        || (d * r + e * n0 * ri - z) % step != 0
                                    {
                                        continue;
                                    }
                                    let dual = index[(n0 * (ri % m) % m) as usize];
                                    if small {
                                        masks[1].add(ix);
                                    }
                                    if large {
                                        masks[1].add(dual);
                                    }
                                    if d == a {
                                        if small {
                                            masks[0].add(ix);
                                        }
                                        if large {
                                            masks[0].add(dual);
                                        }
                                    }
                                }
                            }
                        }
                    }
                    local.push(masks);
                }
                cert.total_rows += plans.len();
                for h in 0..2 {
                    let (order, used) = greedy(&local.iter().map(|x| x[h]).collect::<Vec<_>>());
                    cert.prefixes[h] += used;
                    cert.orders[h].extend(order);
                }
                cert.masks[slot] = local;
            }
        }
        cert
    }
}
impl Certificates {
    pub fn audit(&self, n: u64, p: u64, observed: u128) -> [u128; 2] {
        let loc = (1..p % 630).filter(|&r| gcd(r, 630) == 1).count();
        let mut hits = [0; 2];
        for (i, pair) in self.masks[slot(n)].iter().enumerate() {
            for h in 0..2 {
                if pair[h].has(loc) {
                    hits[h] |= 1u128 << i;
                }
            }
        }
        assert!(
            hits[0] != 0 && hits[1] != 0 && hits[0] & !hits[1] == 0 && hits[1] & !observed == 0
        );
        hits
    }
}

impl Certificates {
    pub fn profile(&self) -> String {
        use std::fmt::Write;
        let mut out=String::from("n0\tbin\trows\tdistinct\tmaximal\tdisjoint\tgreedy_prefix\tgreedy_rank_sum\tlower_rank_sum\n");
        for (cell, masks) in self.masks.iter().enumerate() {
            if !masks.is_empty() {
                let mut values: Vec<_> = masks.iter().map(|p| p[1]).collect();
                values.sort_by_key(|m| m.0);
                values.dedup_by_key(|m| m.0);
                let maximal: Vec<_> = values
                    .iter()
                    .copied()
                    .filter(|x| !values.iter().any(|y| x.0 != y.0 && x.extra(*y) == 0))
                    .collect();
                let disjoint = maximal
                    .iter()
                    .map(|x| x.extra(Mask::default()))
                    .sum::<u32>()
                    == 144;
                let (path, used) = greedy(&masks.iter().map(|x| x[1]).collect::<Vec<_>>());
                let mut seen = Mask::default();
                let mut rank = 0;
                for (r, &i) in path[..used].iter().enumerate() {
                    let x = masks[usize::from(i)][1];
                    rank += (r + 1) * x.extra(seen) as usize;
                    seen.merge(x);
                }
                let mut sizes: Vec<_> = maximal
                    .iter()
                    .map(|x| x.extra(Mask::default()) as usize)
                    .collect();
                sizes.sort_unstable_by(|a, b| b.cmp(a));
                let mut lower = 0;
                let mut remaining = 144usize;
                for s in sizes {
                    lower += remaining;
                    remaining = remaining.saturating_sub(s);
                }
                assert!(lower <= rank && (!disjoint || rank == lower));
                writeln!(
                    out,
                    "{}\t{}\t{}\t{}\t{}\t{}\t{used}\t{rank}\t{lower}",
                    cell / BINS,
                    cell % BINS,
                    masks.len(),
                    values.len(),
                    maximal.len(),
                    u8::from(disjoint)
                )
                .unwrap();
            }
        }
        out
    }
}
