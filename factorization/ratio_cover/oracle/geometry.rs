#[allow(dead_code)]
mod study {
    include!("check.rs");

    struct Filter {
        threshold: Vec<[u64; 64]>,
    }
    impl Filter {
        fn new(cat: &Catalog, width: u32) -> Self {
            let u = 1u128 << (width / 2);
            let mut closest = vec![(0u64, 0u64); K + 1];
            for &(k, a, b) in &cat.pairs {
                if (k % 2 == 1 || (a + b) % 2 == 1) && a > closest[k].0 {
                    closest[k] = (a, b);
                }
            }
            let max_gap: Vec<_> = cat
                .wheel
                .backward
                .iter()
                .map(|g| g.iter().map(|v| v[0]).max().unwrap() as u128)
                .collect();
            let mut threshold = vec![[0u64; 64]; K + 1];
            for k in 1..=K {
                let (a, b) = closest[k];
                for nmod in (1..64).step_by(2) {
                    let g = max_gap[k * nmod % 64];
                    let au = a as u128 * u;
                    let floor = (au * g).isqrt();
                    let root = floor + u128::from(floor * floor < au * g);
                    threshold[k][nmod] =
                        u64::try_from((u * (au + g + 2 * root)).div_ceil(b as u128)).unwrap();
                }
            }
            Self { threshold }
        }
        fn keep(&self, k: usize, n: u64) -> bool {
            n < self.threshold[k][n as usize % 64]
        }
    }

    pub(super) fn run() {
        let cat = Catalog::new();
        println!("bits\tpanel\tbudget\tfiltered\tinputs\thits\tquery_total\tinspected_total\tguaranteed_empty_in_512");
        for width in [32, 40, 48, 56, 60] {
            let model = Incidence::new(&cat, &samples(width, 0xb58d421ed32675a1, MODEL, false));
            let menu = model.greedy(1, 512);
            let filter = Filter::new(&cat, width);
            for (panel, seed) in [
                ("one", 0xe3779b975c8d6143),
                ("two", 0x2c8bf3f72da51e09),
                ("three", 0x1432170358fa903b),
                ("four", 0x92a5c43d07f178bd),
            ] {
                let points = samples(width, seed, PANEL, true);
                let rows = Incidence::new(&cat, &points).rows;
                let mut empty = 0;
                for (&(p, q), row) in points.iter().zip(&rows) {
                    for &c in &menu {
                        if !filter.keep(1 + c / DEPTH, p * q) {
                            empty += 1;
                            assert!(row.binary_search(&c).is_err());
                        }
                    }
                }
                for budget in BUDGETS {
                    for filtered in [false, true] {
                        let (mut hits, mut query_total, mut inspected_total) = (0, 0, 0);
                        for (&(p, q), row) in points.iter().zip(&rows) {
                            let mut queries = 0;
                            for &c in &menu {
                                inspected_total += 1;
                                if filtered && !filter.keep(1 + c / DEPTH, p * q) {
                                    continue;
                                }
                                queries += 1;
                                if row.binary_search(&c).is_ok() {
                                    hits += 1;
                                    break;
                                }
                                if queries == budget {
                                    break;
                                }
                            }
                            query_total += queries;
                        }
                        println!("{width}\t{panel}\t{budget}\t{filtered}\t{PANEL}\t{hits}\t{query_total}\t{inspected_total}\t{empty}");
                    }
                }
            }
        }
    }
}
fn main() {
    study::run();
}
