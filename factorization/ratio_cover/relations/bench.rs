mod scan;

#[allow(dead_code)]
mod study {
    include!("../../divisor_moments/octahedral/wide/bench.rs");
    use super::scan::{self, Mode, Outcome};
    const NAMES: [&str; 5] = ["hart", "equal", "characters", "edwards", "flint"];

    pub fn generate(key: &str, output: &str, labels: &str) {
        let mut state = u64::from_str_radix(key, 16).unwrap();
        let mut seen = BTreeSet::new();
        let mut products = String::from("bits\tn\n");
        let mut answers = String::from("bits\tn\tp\tq\n");
        for width in [40, 48, 56, 60] {
            let mut accepted = 0;
            while accepted < 24 {
                let p = draw_prime(width / 2, &mut state);
                let q = draw_prime(width / 2, &mut state);
                let n = p * q;
                if p != q && n.ilog2() + 1 == width && seen.insert(n) {
                    writeln!(products, "{width}\t{n}").unwrap();
                    writeln!(answers, "{width}\t{n}\t{}\t{}", p.min(q), p.max(q)).unwrap();
                    accepted += 1;
                }
            }
        }
        fs::write(output, products).unwrap();
        fs::write(labels, answers).unwrap();
    }

    fn complete(n: u64, arm: usize) -> ([u64; 2], Outcome) {
        let result = match arm {
            0 => scan::scan(n, Mode::Direct),
            1 => scan::scan(n, Mode::Equal),
            2 => scan::scan(n, Mode::Character),
            _ => Outcome {
                stage: "baseline",
                ..Outcome::default()
            },
        };
        let pair = match result.factor {
            Some(f) => [f.min(n / f), f.max(n / f)],
            None => extract(n, if arm == 4 { 2 } else { 3 }).0,
        };
        (pair, result)
    }

    pub fn measure(file: &str) {
        let input = fs::read_to_string(file).unwrap();
        let ns: Vec<u64> = input
            .lines()
            .skip(1)
            .map(|line| line.split_once('\t').unwrap().1.parse().unwrap())
            .collect();
        assert_eq!(ns.len(), 96);
        for arm in 0..NAMES.len() {
            verify(1009 * 1013, complete(1009 * 1013, arm).0);
        }
        let mut data = String::from("pass\tslot\tbits\tn\tarm\tp\tq\tstage\tindex\tunequal_pairs\tclasses\textract_ns\tcomplete_ns\n");
        for pass in 0..4 {
            for j in 0..ns.len() {
                let ix = (j * 17 + pass * 11) % ns.len();
                let n = ns[ix];
                for slot in 0..NAMES.len() {
                    let arm = (ix + pass + slot) % NAMES.len();
                    let start = Instant::now();
                    let (pair, stats) = black_box(complete(black_box(n), black_box(arm)));
                    let extract = start.elapsed().as_nanos();
                    verify(n, pair);
                    let inclusive = start.elapsed().as_nanos();
                    writeln!(data,"{pass}\t{slot}\t{}\t{n}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{extract}\t{inclusive}",
                        n.ilog2()+1,NAMES[arm], pair[0],pair[1],stats.stage,stats.index,stats.different_pairs,stats.classes).unwrap();
                }
            }
        }
        print!("{data}");
    }
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    match args.get(1).map(String::as_str) {
        Some("check") => scan::validate(),
        Some("generate") => study::generate(&args[2], &args[3], &args[4]),
        Some("measure") => study::measure(&args[2]),
        _ => panic!("use check, generate SEED INPUTS LABELS or measure INPUTS"),
    }
}
