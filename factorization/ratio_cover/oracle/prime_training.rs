#[allow(dead_code)]
mod study {
    include!("check.rs");

    fn bin(n: u64) -> usize {
        ((n >> 37) & 3) as usize
    }

    struct Menus {
        pooled: Vec<usize>,
        bins: Vec<Vec<usize>>,
        counts: Vec<usize>,
    }
    impl Menus {
        fn new(cat: &Catalog, points: &[(u64, u64)]) -> Self {
            let train = |p: &[(u64, u64)]| Incidence::new(cat, p).greedy(1, 512);
            let mut counts = Vec::new();
            let bins = (0..4)
                .map(|b| {
                    let sub: Vec<_> = points
                        .iter()
                        .copied()
                        .filter(|&(p, q)| bin(p * q) == b)
                        .collect();
                    counts.push(sub.len());
                    train(&sub)
                })
                .collect();
            Self {
                pooled: train(points),
                bins,
                counts,
            }
        }

        fn print(&self, law: &str) {
            let write = |b: &str, n: usize, cols: &[usize]| {
                let list: Vec<_> = cols.iter().map(|c| (c / DEPTH + 1).to_string()).collect();
                println!("40\t{law}\t{b}\t{n}\t{}", list.join(","));
            };
            write("all", self.counts.iter().sum(), &self.pooled);
            for b in 0..4 {
                write(&b.to_string(), self.counts[b], &self.bins[b]);
            }
        }
    }

    pub(super) fn run() {
        let cat = Catalog::new();
        let odds = samples(40, 0xb39adc20541bd4f8, 32768, false);
        let primes = samples(40, 0x520bc9763d5ea134, 32768, true);
        let training_products: HashSet<_> =
            odds.iter().chain(&primes).map(|&(p, q)| p * q).collect();
        let surrogate = Menus::new(&cat, &odds);
        let reference = Menus::new(&cat, &primes);
        if std::env::args().nth(1).as_deref() == Some("menus") {
            println!("bits\tlaw\tbin\ttraining_rows\tmultipliers_in_test_order");
            surrogate.print("odd");
            reference.print("prime");
            return;
        }
        let mut exclude = training_products;
        println!("panel\tn\todd_pooled\tprime_pooled\todd_four\tprime_four");
        for (panel, seed) in [("seven", 0x38ed2f6f1ac90273), ("eight", 0x76a4993abc01ef42)] {
            let pool = samples(40, seed, 1200, true);
            let points: Vec<_> = pool
                .into_iter()
                .filter(|&(p, q)| exclude.insert(p * q))
                .take(1024)
                .collect();
            assert_eq!(points.len(), 1024);
            let incid = Incidence::new(&cat, &points);
            for (&(p, q), row) in points.iter().zip(&incid.rows) {
                let n = p * q;
                let first = |cols: &[usize]| {
                    cols.iter()
                        .position(|c| row.binary_search(c).is_ok())
                        .map_or(0, |i| i + 1)
                };
                let b = bin(n);
                println!(
                    "{panel}\t{n}\t{}\t{}\t{}\t{}",
                    first(&surrogate.pooled),
                    first(&reference.pooled),
                    first(&surrogate.bins[b]),
                    first(&reference.bins[b])
                );
            }
        }
    }
}
fn main() {
    study::run();
}
