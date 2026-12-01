#[allow(dead_code)]
mod study {
    include!("../../octahedral/wide/bench.rs");
    include!("../../cm_stage2/pilot/curve.rs");
    include!("../bench/curves.rs");

    const POINTS: [(i64, i64); 6] = [
        (7, 44),
        (15, 81),
        (-11, 71),
        (-14, 100),
        (16, 172),
        (-23, 197),
    ];
    const NAMES: [&str; 4] = ["catalog", "random", "parameter", "edwards"];
    const ORDERS: [[usize; 4]; 4] = [[0, 1, 3, 2], [1, 2, 0, 3], [2, 3, 1, 0], [3, 0, 2, 1]];

    fn certify_catalog() {
        for (i, (x, y)) in POINTS.iter().copied().enumerate() {
            let b = 1593 << i;
            assert_eq!(y * y, x.pow(3) + b);
            assert_ne!((x.pow(4) - 8 * b * x) % (4 * y * y), 0);
        }
    }

    fn generate(input: &str, labels: &str) {
        let mut rng = 0x92d4a177c60f310b;
        let mut publics = String::from("bits\tn\n");
        let mut answers = String::from("bits\tn\tp\tq\n");
        let mut seen = BTreeSet::new();
        for bits in [48, 56, 60] {
            let mut used = 0;
            while used < 48 {
                let a = draw_prime(bits / 2, &mut rng);
                let b = draw_prime(bits / 2, &mut rng);
                let n = a * b;
                if a == b || n.ilog2() + 1 != bits || !seen.insert(n) {
                    continue;
                }
                writeln!(publics, "{bits}\t{n}").unwrap();
                writeln!(answers, "{bits}\t{n}\t{}\t{}", a.min(b), a.max(b)).unwrap();
                used += 1;
            }
        }
        fs::write(input, publics).unwrap();
        fs::write(labels, answers).unwrap();
    }

    fn prefix(n: u64, arm: usize) -> (Option<u64>, usize, &'static str) {
        if arm == 1 {
            return screen::<true>(n, 6);
        }
        if arm == 3 {
            return (None, 0, "baseline");
        }
        let g = gcd(n, 6);
        if g > 1 {
            return ((g < n).then_some(g), 0, "small");
        }
        let m = Montgomery::new(n);
        let mut ec = MarkedCurve::<true> {
            m,
            a: 0,
            exceptional: Signals::new(m),
        };
        for (i, (x, y)) in POINTS.iter().copied().enumerate() {
            let (x, y) = if arm == 0 {
                let g = gcd(n, 1593 << i);
                if g == n {
                    continue;
                }
                if g > 1 {
                    return (Some(g), i + 1, "discriminant");
                }
                (x.rem_euclid(n as i64) as u64, y as u64 % n)
            } else {
                let mut rng = seed(n, i);
                let t = draw_residue(&mut rng, n);
                if t < 2 {
                    continue;
                }
                for d in [gcd(t, n), gcd(t - 1, n)] {
                    if d > 1 {
                        return (Some(d), i + 1, "axis");
                    }
                }
                (t, t)
            };
            let point = Jacob {
                x: m.encode(x),
                y: m.encode(y),
                z: m.one,
            };
            let (d, stage) = ec.search(point);
            if d.is_some() {
                return (d, i + 1, stage);
            }
        }
        (None, 6, "miss")
    }
    fn run_one(n: u64, arm: usize) -> ([u64; 2], usize, &'static str, &'static str) {
        let (d, k, stage) = prefix(n, arm);
        if let Some(d) = d {
            assert!(d > 1 && d < n && n % d == 0);
            let q = n / d;
            ([d.min(q), d.max(q)], k, stage, "family")
        } else {
            let (pq, _, source) = extract(n, 3);
            (
                pq,
                k,
                stage,
                if source == "direct" {
                    "edwards"
                } else {
                    "flint"
                },
            )
        }
    }
    pub(super) fn run(args: &[String]) {
        certify_catalog();
        if args[1] == "panel" {
            generate(&args[2], &args[3]);
            return;
        }
        assert_eq!(args[1], "bench");
        let inputs = fs::read_to_string(&args[2]).unwrap();
        let cases: Vec<(u32, u64)> = inputs
            .lines()
            .skip(1)
            .map(|s| {
                let (bits, n) = s.split_once('\t').unwrap();
                (bits.parse().unwrap(), n.parse().unwrap())
            })
            .collect();
        assert_eq!(cases.len(), 144);
        for arm in 0..4 {
            verify(1009 * 1013, run_one(1009 * 1013, arm).0);
        }
        let mut raw = Vec::with_capacity(4 * 4 * 144);
        for pass in 0..4 {
            for k in 0..144 {
                let index = (37 * k + 11 * pass) % 144;
                let (bits, n) = cases[index];
                for (slot, &arm) in ORDERS[(pass + index) % 4].iter().enumerate() {
                    let start = Instant::now();
                    let (factors, steps, stage, source) =
                        black_box(run_one(black_box(n), black_box(arm)));
                    let e = start.elapsed().as_nanos();
                    verify(black_box(n), black_box(factors));
                    let t = start.elapsed().as_nanos();
                    raw.push((
                        pass, slot, bits, n, arm, factors, steps, stage, source, e, t,
                    ));
                }
            }
        }
        println!(
            "pass\tslot\tbits\tn\tarm\tp\tq\tattempts\tstage\tsource\textract_ns\tcomplete_ns"
        );
        for (pass, slot, bits, n, arm, [p, q], k, stage, source, e, t) in raw {
            println!(
                "{pass}\t{slot}\t{bits}\t{n}\t{}\t{p}\t{q}\t{k}\t{stage}\t{source}\t{e}\t{t}",
                NAMES[arm]
            );
        }
    }
}
fn main() {
    study::run(&std::env::args().collect::<Vec<_>>());
}
