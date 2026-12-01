#[allow(dead_code)]
mod study {
    include!("../../octahedral/wide/bench.rs");
    include!("../../cm_stage2/pilot/curve.rs");
    include!("curves.rs");
    include!("check.rs");
    const METHODS: [&str; 7] = [
        "cm1",
        "cm4",
        "cm12",
        "general1",
        "general4",
        "general12",
        "edwards",
    ];
    const BUDGETS: [usize; 3] = [1, 4, 12];
    fn solve(n: u64, arm: usize) -> ([u64; 2], &'static str, usize, &'static str) {
        let (d, attempts, stage) = match arm {
            0..=2 => screen::<true>(n, BUDGETS[arm]),
            3..=5 => screen::<false>(n, BUDGETS[arm - 3]),
            6 => (None, 0, "baseline"),
            _ => unreachable!(),
        };
        if let Some(d) = d {
            assert!(d > 1 && d < n && n % d == 0);
            let q = n / d;
            return ([d.min(q), d.max(q)], "family", attempts, stage);
        }
        let (pair, _, source) = extract(n, 3);
        (
            pair,
            if source == "direct" {
                "edwards"
            } else {
                "flint"
            },
            attempts,
            stage,
        )
    }

    pub(super) fn run(args: &[String]) {
        if args[1] == "check" {
            validate();
            return;
        }
        assert_eq!(args[1], "bench");
        let input = fs::read_to_string(&args[2]).unwrap();
        let cases: Vec<(u32, u64)> = input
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
        for arm in 0..7 {
            verify(1009 * 1013, solve(black_box(1009 * 1013), arm).0);
        }
        let mut rows = Vec::with_capacity(144 * 7 * 4);
        for pass in 0..4 {
            for k in 0..cases.len() {
                let index = (37 * k + 11 * pass) % 144;
                let (bits, n) = cases[index];
                for slot in 0..7 {
                    let offset = if pass % 2 == 0 { slot } else { 7 - slot };
                    let arm = (index + 2 * pass + offset) % 7;
                    let start = Instant::now();
                    let (pair, source, attempts, stage) =
                        black_box(solve(black_box(n), black_box(arm)));
                    let extract_ns = start.elapsed().as_nanos();
                    verify(n, black_box(pair));
                    let complete_ns = start.elapsed().as_nanos();
                    rows.push((
                        pass,
                        slot,
                        bits,
                        n,
                        arm,
                        pair,
                        source,
                        attempts,
                        stage,
                        extract_ns,
                        complete_ns,
                    ));
                }
            }
        }
        let mut out = String::from(
            "pass\tslot\tbits\tn\tarm\tp\tq\tsource\tattempts\tstage\textract_ns\tcomplete_ns\n",
        );
        for (pass, slot, bits, n, arm, [p, q], source, attempts, stage, e, t) in rows {
            writeln!(out,"{pass}\t{slot}\t{bits}\t{n}\t{}\t{p}\t{q}\t{source}\t{attempts}\t{stage}\t{e}\t{t}",METHODS[arm]).unwrap();
        }
        print!("{out}");
    }
}
fn main() {
    study::run(&std::env::args().collect::<Vec<_>>());
}
