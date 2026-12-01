mod solver;
#[allow(dead_code)]
mod study {
    include!("../../octahedral/wide/bench.rs");
    include!("throughput.rs");
    const METHODS: [&str; 3] = ["RM", "scalar", "Edwards"];
    pub fn fresh(inputs: &str, labels: &str) {
        let mut state = 0x72c63b7d1984e2af;
        let mut seen = BTreeSet::new();
        let mut ns = String::from("bits\tn\n");
        let mut truth = String::from("bits\tn\tp\tq\n");
        for bits in [48, 56, 60] {
            let mut accepted = 0;
            while accepted < 10 {
                let p = draw_prime(bits / 2, &mut state);
                let q = draw_prime(bits / 2, &mut state);
                let n = p * q;
                if p != q && n.ilog2() + 1 == bits && seen.insert(n) {
                    writeln!(ns, "{bits}\t{n}").unwrap();
                    writeln!(truth, "{bits}\t{n}\t{}\t{}", p.min(q), p.max(q)).unwrap();
                    accepted += 1;
                }
            }
        }
        fs::write(inputs, ns).unwrap();
        fs::write(labels, truth).unwrap();
    }
    fn solve(n: u64, arm: usize) -> ([u64; 2], &'static str, &'static str) {
        let (factor, stage) = if arm == 2 {
            (None, "baseline")
        } else {
            super::solver::screen(n, arm == 0)
        };
        if let Some(p) = factor {
            assert!(p > 1 && p < n && n % p == 0);
            let q = n / p;
            ([p.min(q), p.max(q)], "probe", stage)
        } else {
            let (pair, _, service) = extract(n, 3);
            (
                pair,
                if service == "direct" {
                    "Edwards"
                } else {
                    "FLINT"
                },
                stage,
            )
        }
    }
    pub fn measure(inputs: &str) {
        let panel = fs::read_to_string(inputs).unwrap();
        let rows: Vec<(u32, u64)> = panel
            .lines()
            .skip(1)
            .map(|l| {
                let (bits, n) = l.split_once('\t').unwrap();
                (bits.parse().unwrap(), n.parse().unwrap())
            })
            .collect();
        assert_eq!(rows.len(), 30);
        for arm in 0..3 {
            verify(1009 * 1013, solve(1009 * 1013, arm).0);
        }
        let mut samples = Vec::new();
        for pass in 0..3 {
            for k in 0..30 {
                let ix = (7 * k + 11 * pass) % 30;
                let (bits, n) = rows[ix];
                assert_eq!(n.ilog2() + 1, bits);
                for slot in 0..3 {
                    let arm = (ix + pass + slot) % 3;
                    let start = Instant::now();
                    let (f, source, stage) = black_box(solve(black_box(n), black_box(arm)));
                    let ex = start.elapsed().as_nanos();
                    verify(n, black_box(f));
                    let incl = start.elapsed().as_nanos();
                    samples.push((pass, slot, bits, n, arm, f, source, stage, ex, incl));
                }
            }
        }
        println!("pass\tslot\tbits\tn\tarm\tp\tq\tsource\tstage\textract_ns\tinclusive_ns");
        for (pass, slot, bits, n, arm, [p, q], source, stage, ex, incl) in samples {
            println!(
                "{pass}\t{slot}\t{bits}\t{n}\t{}\t{p}\t{q}\t{source}\t{stage}\t{ex}\t{incl}",
                METHODS[arm]
            );
        }
    }
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    match args[1].as_str() {
        "worker" => study::worker(),
        "throughput" => study::throughput(&args[2]),
        "panel" => study::fresh(&args[2], &args[3]),
        "measure" => study::measure(&args[2]),
        "replay" => println!("{:?}", solver::replay()),
        _ => panic!("panel INPUT LABEL, measure INPUT, or replay"),
    }
}
