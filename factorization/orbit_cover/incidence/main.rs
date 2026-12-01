#[allow(dead_code)]
#[path = "../bench/progression.rs"]
mod progression;
mod collector {
    include!("../bench/extension.rs");
    include!("learn.rs");
    include!("cover.rs");
}
#[allow(dead_code)]
mod study {
    include!("../../divisor_moments/octahedral/wide/bench.rs");
    use crate::{
        collector::{Model, Training},
        progression::Stats,
    };
    include!(env!("INC_REFERENCE"));
    use std::path::Path;
    const INC_ARMS: [&str; 5] = ["cached630", "cost630", "learn630", "trainedHart", "Edwards"];
    fn fresh(bits: u32, state: &mut u64, seen: &mut BTreeSet<u64>) -> (u64, u64, u64) {
        loop {
            let a = draw_prime(bits / 2, state);
            let b = draw_prime(bits / 2, state);
            let n = a * b;
            if a != b && n.ilog2() + 1 == bits && seen.insert(n) {
                return (n, a.min(b), a.max(b));
            }
        }
    }
    pub fn train(path: &Path) {
        let mut t = Model::new();
        let mut seen = BTreeSet::new();
        let mut state = 0xd382cf92540a671bu64;
        let mut bytes = Vec::new();
        let mut setup =
            String::from("bits\tinputs\tmodel_bytes\tbytes_per_order\tcollect_ns\torder_ns\n");
        for bits in [32, 40] {
            let mut group = Training::new(&t);
            let start = Instant::now();
            for _ in 0..262144 {
                let (n, p, q) = fresh(bits, &mut state, &mut seen);
                group.observe(&mut t, n, p, q);
            }
            let collect = start.elapsed().as_nanos();
            let start = Instant::now();
            let [cheap, learn] = group.orders(&t);
            writeln!(
                setup,
                "{bits}\t262144\t{}\t{}\t{collect}\t{}",
                t.bytes(),
                cheap.len(),
                start.elapsed().as_nanos()
            )
            .unwrap();
            bytes.extend(cheap);
            bytes.extend(learn);
        }
        fs::write(path.join("orders.bin"), bytes).unwrap();
        fs::write(path.join("setup.tsv"), setup).unwrap();
        for (panel, mut seed) in [
            ("primary", 0x7498c162e8b03a57),
            ("confirmation", 0x18e7366bd05a294f),
        ] {
            let mut inp = String::from("bits\tn\n");
            let mut lab = String::from("bits\tn\tp\tq\n");
            let mut inc = String::from("bits\tn\torbits\tassigned_index\thits\thit_rows\n");
            for bits in [32, 40] {
                for i in 0..512 {
                    let (n, p, q) = fresh(bits, &mut seed, &mut seen);
                    let (mask, own, orbits) = t.held_incidence(n, p, q, i < 64);
                    writeln!(inp, "{bits}\t{n}").unwrap();
                    writeln!(lab, "{bits}\t{n}\t{p}\t{q}").unwrap();
                    writeln!(
                        inc,
                        "{bits}\t{n}\t{orbits}\t{own}\t{}\t{mask:x}",
                        mask.count_ones()
                    )
                    .unwrap();
                }
            }
            fs::write(path.join(format!("{panel}.tsv")), inp).unwrap();
            fs::write(path.join(format!("{panel}_labels.tsv")), lab).unwrap();
            fs::write(path.join(format!("{panel}_incidence.tsv")), inc).unwrap();
        }
    }
    pub fn structural(path: &Path) {
        let mut table = Model::new();
        let mut seen = BTreeSet::new();
        let mut replay = 0xd382cf92540a671bu64;
        for bits in [32, 40] {
            for _ in 0..262144 {
                fresh(bits, &mut replay, &mut seen);
            }
        }
        for seed in [0x7498c162e8b03a57, 0x18e7366bd05a294f] {
            let mut st = seed;
            for bits in [32, 40] {
                for _ in 0..512 {
                    fresh(bits, &mut st, &mut seen);
                }
            }
        }
        let mut all = Vec::new();
        let mut setup = String::from(
            "bits\tcache_rows\tunit_prefix_sum\tredistribution_prefix_sum\tbuild_ns\n",
        );
        let mut certificates = Vec::new();
        for bits in [32, 40] {
            let start = Instant::now();
            let cert = table.certificates(bits);
            writeln!(
                setup,
                "{bits}\t{}\t{}\t{}\t{}",
                cert.total_rows,
                cert.prefixes[0],
                cert.prefixes[1],
                start.elapsed().as_nanos()
            )
            .unwrap();
            for order in &cert.orders {
                all.extend(order);
            }
            fs::write(path.join(format!("cover_{bits}.tsv")), cert.profile()).unwrap();
            certificates.push(cert);
        }
        fs::write(path.join("structural.bin"), all).unwrap();
        fs::write(path.join("structural_setup.tsv"), setup).unwrap();
        for (panel, mut seed) in [
            ("struct_one", 0xafb56e23017d4c89),
            ("struct_two", 0x3259da7823fc016b),
        ] {
            let mut input = String::from("bits\tn\n");
            let mut labels = String::from("bits\tn\tp\tq\n");
            let mut inc = String::from(
                "bits\tn\torbits\tassigned_index\thits\thit_rows\tunit_rows\tredistributed_rows\n",
            );
            for bits in [32, 40] {
                for i in 0..512 {
                    let (n, p, q) = fresh(bits, &mut seed, &mut seen);
                    let (mask, own, orbits) = table.held_incidence(n, p, q, i < 64);
                    let cert = certificates[usize::from(bits == 40)].audit(n, p, mask);
                    writeln!(input, "{bits}\t{n}").unwrap();
                    writeln!(labels, "{bits}\t{n}\t{p}\t{q}").unwrap();
                    writeln!(
                        inc,
                        "{bits}\t{n}\t{orbits}\t{own}\t{}\t{mask:x}\t{:x}\t{:x}",
                        mask.count_ones(),
                        cert[0],
                        cert[1]
                    )
                    .unwrap();
                }
            }
            fs::write(path.join(format!("{panel}.tsv")), input).unwrap();
            fs::write(path.join(format!("{panel}_labels.tsv")), labels).unwrap();
            fs::write(path.join(format!("{panel}_incidence.tsv")), inc).unwrap();
        }
    }
    pub fn measure(path: &Path, input: &str, structural: Option<&Path>, balanced: bool) {
        let bytes = fs::read(path).unwrap();
        let mut pos = 0;
        let mut tables = vec![Model::new()];
        for _ in 0..4 {
            let mut model = Model::new();
            pos += model.restore_order(&bytes[pos..]);
            tables.push(model);
        }
        assert_eq!(pos, bytes.len());
        if let Some(file) = structural {
            let more = fs::read(file).unwrap();
            let mut next = 0;
            for _ in 0..4 {
                let mut t = Model::new();
                next += t.restore_order(&more[next..]);
                tables.push(t);
            }
            assert_eq!(next, more.len());
        }
        let names = &[
            "cached630",
            "cost630",
            "learn630",
            "trainedHart",
            "Edwards",
            "unitCover",
            "redisCover",
        ][..if balanced {
            6
        } else if structural.is_some() {
            7
        } else {
            5
        }];
        let r = Reference::new();
        let text = fs::read_to_string(input).unwrap();
        let ns: Vec<u64> = text
            .lines()
            .skip(1)
            .map(|line| line.split_once('\t').unwrap().1.parse().unwrap())
            .collect();
        let complete = |n: u64, id: usize| {
            let w = n.ilog2() + 1;
            let (factor, work) = match id {
                0 => tables[0].solve(n, true),
                1 | 2 => tables[id + 2 * usize::from(w == 40)].solve(n, true),
                3 => r.split(n),
                4 => (None, Stats::default()),
                5 | 6 => tables[id + 2 * usize::from(w == 40)].solve(n, true),
                _ => unreachable!(),
            };
            if id < 3 || id > 4 {
                assert!(factor.is_some());
            }
            let pair = if let Some(f) = factor {
                [f.min(n / f), f.max(n / f)]
            } else {
                extract(n, 3).0
            };
            (pair, work, factor.is_some())
        };
        for id in 0..names.len() {
            verify(653843512937, complete(653843512937, id).0);
        }
        let mut out=String::from("pass\tslot\tbits\tn\tarm\tp\tq\tfront\tclasses\tcandidates\tsquares\textract_ns\tcomplete_ns\n");
        for pass in 0..4 {
            for j in 0..ns.len() {
                let ix = (17 * j + pass * 11) % ns.len();
                let base_ix = ix;
                for slot in 0..names.len() {
                    let id = (base_ix + pass + slot) % names.len();
                    let n = ns[if balanced {
                        (base_ix + id * 173) % ns.len()
                    } else {
                        base_ix
                    }];
                    let start = Instant::now();
                    let (pair, work, hit) = black_box(complete(black_box(n), black_box(id)));
                    let ex = start.elapsed().as_nanos();
                    verify(n, pair);
                    let total = start.elapsed().as_nanos();
                    writeln!(
                        out,
                        "{pass}\t{slot}\t{}\t{n}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{ex}\t{total}",
                        n.ilog2() + 1,
                        names[id],
                        pair[0],
                        pair[1],
                        u8::from(hit),
                        work.classes,
                        work.candidates,
                        work.squares
                    )
                    .unwrap();
                }
            }
        }
        print!("{out}");
    }
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    match args[1].as_str() {
        "balanced" => study::measure(
            std::path::Path::new(&args[2]),
            &args[4],
            Some(std::path::Path::new(&args[3])),
            true,
        ),
        "cover" => study::structural(std::path::Path::new(&args[2])),
        "measure_cover" => study::measure(
            std::path::Path::new(&args[2]),
            &args[4],
            Some(std::path::Path::new(&args[3])),
            false,
        ),
        "train" => study::train(std::path::Path::new(&args[2])),
        "measure" => study::measure(std::path::Path::new(&args[2]), &args[3], None, false),
        _ => panic!("use train DIR or measure ORDERS INPUT"),
    }
}
