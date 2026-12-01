#[allow(dead_code)]
mod shared {
    include!("../../octahedral/wide/bench.rs");
    include!("curve.rs");
    include!("check.rs");

    const CM_ARMS: [&str; 4] = ["cube_x", "plain_x", "cube_index", "edwards"];
    const CM_ORDERS: [[usize; 4]; 4] = [[0, 1, 3, 2], [1, 2, 0, 3], [2, 3, 1, 0], [3, 0, 2, 1]];
    fn solve(n: u64, arm: usize) -> ([u64; 2], &'static str, &'static str, usize) {
        let (d, stage, tests) = if arm < 3 {
            first_curve(n, arm)
        } else {
            (None, "baseline", 0)
        };
        if let Some(d) = d {
            assert!(d > 1 && d < n && n.is_multiple_of(d));
            let q = n / d;
            return ([d.min(q), d.max(q)], "first_curve", stage, tests);
        }
        let (pair, _, source) = extract(n, 3);
        (
            pair,
            if source == "direct" {
                "edwards"
            } else {
                "flint"
            },
            stage,
            tests,
        )
    }
    pub(super) fn run(args: &[String]) {
        if args[1] == "check" {
            checks();
            return;
        }
        if args[1] == "witnesses" {
            witnesses();
            return;
        }
        assert_eq!(args[1], "bench");
        let file = std::fs::read_to_string(&args[2]).unwrap();
        let cases: Vec<(u32, u64)> = file
            .lines()
            .skip(1)
            .map(|row| {
                let (bits, n) = row.split_once('\t').unwrap();
                (bits.parse().unwrap(), n.parse().unwrap())
            })
            .collect();
        assert_eq!(cases.len(), 144);
        for &(bits, n) in &cases {
            assert_eq!(n.ilog2() + 1, bits);
        }
        for arm in 0..4 {
            verify(1009 * 1013, solve(black_box(1009 * 1013), arm).0);
        }
        let mut rows = Vec::with_capacity(cases.len() * 16);
        for pass in 0..4 {
            for k in 0..cases.len() {
                let idx = (37 * k + 11 * pass) % cases.len();
                let (bits, n) = cases[idx];
                for (slot, arm) in CM_ORDERS[(idx + pass) % 4].into_iter().enumerate() {
                    let start = Instant::now();
                    let (pair, source, stage, tests) =
                        black_box(solve(black_box(n), black_box(arm)));
                    let ext = start.elapsed().as_nanos();
                    verify(black_box(n), black_box(pair));
                    let total = start.elapsed().as_nanos();
                    rows.push((
                        pass, slot, bits, n, arm, pair, source, stage, tests, ext, total,
                    ));
                }
            }
        }
        let mut out = String::from(
            "pass\tslot\tbits\tn\tarm\tp\tq\tsource\tcm_stage\tprobes\textract_ns\tcomplete_ns\n",
        );
        for (pass, slot, bits, n, arm, [p, q], source, stage, tests, ext, total) in rows {
            writeln!(out,"{pass}\t{slot}\t{bits}\t{n}\t{}\t{p}\t{q}\t{source}\t{stage}\t{tests}\t{ext}\t{total}",CM_ARMS[arm]).unwrap();
        }
        print!("{out}");
    }
}
fn main() {
    shared::run(&std::env::args().collect::<Vec<_>>());
}
