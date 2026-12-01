mod kernel;
#[allow(dead_code)]
mod study {
    include!("../../divisor_moments/octahedral/wide/bench.rs");
    use super::kernel::Tables;
    const NAMES: [&str; 9] = [
        "cover128",
        "cover512",
        "sequence128",
        "sequence512",
        "Hart480_128",
        "Hart480_512",
        "stride315_512",
        "Edwards",
        "FLINT",
    ];
    pub fn panels() {
        for (name, mut state) in [
            ("primary", 0xc609ef743e2dba81),
            ("confirmation", 0x4ec413a9bde0357f),
        ] {
            let mut expected = String::from("bits\tn\tp\tq\n");
            let mut inputs = String::from("bits\tn\n");
            let mut seen = BTreeSet::new();
            for bits in [40, 48, 56, 60] {
                let mut count = 0;
                while count < 48 {
                    let p = draw_prime(bits / 2, &mut state);
                    let q = draw_prime(bits / 2, &mut state);
                    let n = p * q;
                    if p != q && n.ilog2() + 1 == bits && seen.insert(n) {
                        writeln!(inputs, "{bits}\t{n}").unwrap();
                        writeln!(expected, "{bits}\t{n}\t{}\t{}", p.min(q), p.max(q)).unwrap();
                        count += 1;
                    }
                }
            }
            fs::write(format!("{name}_inputs.tsv"), inputs).unwrap();
            fs::write(format!("{name}_labels.tsv"), expected).unwrap();
        }
    }
    fn solve(n: u64, arm: usize) -> ([u64; 2], usize, &'static str) {
        assert!(n >= 32 && n < (1 << 60) && n % 2 == 1);
        if arm == 8 {
            return (flint(n), 0, "FLINT");
        }
        let (factor, steps) = if arm == 7 {
            (None, 0)
        } else {
            Tables::global().search(n, arm)
        };
        if let Some(p) = factor {
            assert_eq!(n % p, 0);
            let q = n / p;
            return ([p.min(q), p.max(q)], steps, "square");
        }
        let (f, _, status) = extract(n, 3);
        (
            f,
            steps,
            if status == "direct" {
                "Edwards"
            } else {
                "FLINT"
            },
        )
    }
    fn read_inputs(path: &str) -> Vec<u64> {
        let content = fs::read_to_string(path).unwrap();
        let rows = content
            .lines()
            .skip(1)
            .map(|s| {
                let (bits, n) = s.split_once('\t').unwrap();
                let n: u64 = n.parse().unwrap();
                assert_eq!(n.ilog2() + 1, bits.parse::<u32>().unwrap());
                n
            })
            .collect::<Vec<_>>();
        assert_eq!(rows.len(), 192);
        rows
    }
    pub fn measure(path: &str) {
        let ns = read_inputs(path);
        for i in 0..NAMES.len() {
            verify(1009 * 1013, solve(1009 * 1013, i).0)
        }
        let mut results = Vec::new();
        for pass in 0..3 {
            for pos in 0..ns.len() {
                let ix = (pos * 13 + pass * 17) % ns.len();
                let n = ns[ix];
                for slot in 0..NAMES.len() {
                    let arm = (ix + pass + slot) % NAMES.len();
                    let start = Instant::now();
                    let (pair, steps, source) = black_box(solve(black_box(n), black_box(arm)));
                    let ex = start.elapsed().as_nanos();
                    verify(n, pair);
                    let full = start.elapsed().as_nanos();
                    results.push((pass, slot, n, NAMES[arm], pair, steps, source, ex, full));
                }
            }
        }
        println!("pass\tslot\tbits\tn\tarm\tp\tq\tentries\tsource\textract_ns\tinclusive_ns");
        for (pass, slot, n, arm, [p, q], steps, source, ex, full) in results {
            println!(
                "{pass}\t{slot}\t{}\t{n}\t{arm}\t{p}\t{q}\t{steps}\t{source}\t{ex}\t{full}",
                n.ilog2() + 1
            );
        }
    }
    pub fn worker() {
        use std::io::{self, BufRead, Write};
        let input = io::stdin().lock();
        let mut output = io::stdout().lock();
        for line in input.lines() {
            let line = line.unwrap();
            let mut words = line.split_whitespace();
            let arm = words.next().unwrap().parse().unwrap();
            let mut hash = 0u64;
            let mut count = 0;
            for s in words {
                let n = s.parse().unwrap();
                let (pair, _, _) = black_box(solve(black_box(n), arm));
                verify(n, pair);
                hash = hash.rotate_left(13) ^ pair[0] ^ pair[1].rotate_left(31);
                count += 1;
            }
            writeln!(output, "{count} {hash}").unwrap();
            output.flush().unwrap();
        }
    }
    pub fn setup() {
        let begin = Instant::now();
        let t = Tables::global();
        let setup_ns = begin.elapsed().as_nanos();
        let (reserved, hash) = t.inventory();
        println!("{setup_ns}\t{}\t{reserved}\t{hash:016x}", t.bytes());
    }
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    match args[1].as_str() {
        "panel" => study::panels(),
        "bench" => study::measure(&args[2]),
        "worker" => study::worker(),
        "check" => kernel::Tables::global().check(),
        "setup" => study::setup(),
        _ => panic!("panel, check, setup, bench FILE, or worker"),
    }
}
