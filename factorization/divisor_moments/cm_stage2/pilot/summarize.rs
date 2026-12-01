use std::collections::{BTreeMap, BTreeSet};
use std::io::{self, BufRead};

const ARMS: [&str; 4] = ["cube_x", "plain_x", "cube_index", "edwards"];
struct Row {
    pass: usize,
    slot: usize,
    source: String,
    stage: String,
    t: [u64; 2],
}
fn main() {
    let labels_file = std::fs::read_to_string(std::env::args().nth(1).expect("label TSV")).unwrap();
    let mut expected = BTreeMap::new();
    for line in labels_file.lines().skip(1) {
        let v: Vec<u64> = line.split('\t').map(|s| s.parse().unwrap()).collect();
        let (bits, n, p, q) = (v[0], v[1], v[2], v[3]);
        assert!(p < q && p * q == n && u64::from(n.ilog2() + 1) == bits);
        assert!([p, q]
            .into_iter()
            .all(|r| r >= 2 && (2..=r.isqrt()).all(|d| r % d != 0)));
        assert!(expected.insert(n, (bits, p, q)).is_none());
    }
    assert_eq!(expected.len(), 144);
    let mut data: BTreeMap<(u64, u64, usize), Vec<Row>> = BTreeMap::new();
    for line in io::stdin().lock().lines().skip(1) {
        let line = line.unwrap();
        let f: Vec<_> = line.split('\t').collect();
        assert_eq!(f.len(), 12);
        let (b, n, p, q) = (
            f[2].parse().unwrap(),
            f[3].parse().unwrap(),
            f[5].parse().unwrap(),
            f[6].parse().unwrap(),
        );
        assert_eq!(expected[&n], (b, p, q));
        let a = ARMS.iter().position(|&s| s == f[4]).unwrap();
        let probes: u32 = f[9].parse().unwrap();
        assert_eq!(
            probes,
            if matches!(f[8], "comparison" | "miss") {
                80
            } else {
                0
            }
        );
        let row = Row {
            pass: f[0].parse().unwrap(),
            slot: f[1].parse().unwrap(),
            source: f[7].into(),
            stage: f[8].into(),
            t: [f[10].parse().unwrap(), f[11].parse().unwrap()],
        };
        assert!(row.t[1] >= row.t[0]);
        data.entry((b, n, a)).or_default().push(row);
    }
    assert_eq!(data.len(), 144 * 4);
    println!("bits\tarm\tinputs\tstage1_hits\ttable_hits\tcomparison_hits\tedwards_hits\tflint\tmean_median_extract_ns\tmean_median_complete_ns");
    let mut pass_rows = Vec::new();
    let mut intersections = BTreeMap::new();
    for bits in [48, 56, 60] {
        let mut pass_times = [[[0u64; 2]; 4]; 4];
        for (arm, name) in ARMS.iter().enumerate() {
            let mut counts = [0; 5];
            let mut totals = [0.0; 2];
            for (&(width, n, a), v) in &data {
                if width != bits || a != arm {
                    continue;
                }
                assert_eq!(v.len(), 4);
                assert_eq!(v.iter().map(|r| r.pass).collect::<BTreeSet<_>>().len(), 4);
                assert_eq!(v.iter().map(|r| r.slot).collect::<BTreeSet<_>>().len(), 4);
                assert!(v
                    .iter()
                    .all(|r| r.source == v[0].source && r.stage == v[0].stage));
                let category = match (v[0].source.as_str(), v[0].stage.as_str()) {
                    ("first_curve", "stage1" | "discriminant") => 0,
                    ("first_curve", "table") => 1,
                    ("first_curve", "comparison") => 2,
                    ("edwards", _) => 3,
                    ("flint", _) => 4,
                    other => panic!("bad stage {other:?}"),
                };
                counts[category] += 1;
                if arm == 0 {
                    let mask = (0..3).fold(0, |acc, k| {
                        acc | if data[&(bits, n, k)][0].source == "first_curve" {
                            1 << k
                        } else {
                            0
                        }
                    });
                    *intersections.entry((bits, mask)).or_insert(0) += 1;
                }
                for k in 0..2 {
                    let mut ts: Vec<_> = v.iter().map(|r| r.t[k]).collect();
                    ts.sort_unstable();
                    totals[k] += (ts[1] + ts[2]) as f64 / 2.0;
                    for r in v {
                        pass_times[r.pass][arm][k] += r.t[k];
                    }
                }
            }
            assert_eq!(counts.iter().sum::<usize>(), 48);
            println!(
                "{bits}\t{name}\t48\t{}\t{}\t{}\t{}\t{}\t{:.2}\t{:.2}",
                counts[0],
                counts[1],
                counts[2],
                counts[3],
                counts[4],
                totals[0] / 48.0,
                totals[1] / 48.0
            );
        }
        for (j, ts) in pass_times.iter().enumerate() {
            let values: Vec<_> = (0..2)
                .flat_map(|metric| {
                    (0..3).map(move |arm| {
                        format!("{:.3}", ts[arm][metric] as f64 / ts[3][metric] as f64)
                    })
                })
                .collect();
            pass_rows.push(format!("{bits}\t{j}\t{}", values.join("\t")));
        }
    }
    println!("\nbits\tpass\tcube_x/edwards_extract\tplain_x/edwards_extract\tcube_index/edwards_extract\tcube_x/edwards_complete\tplain_x/edwards_complete\tcube_index/edwards_complete");
    for row in pass_rows {
        println!("{row}");
    }
    println!("\nbits\tcube_x\tplain_x\tcube_index\tinputs");
    for ((b, mask), count) in intersections {
        println!(
            "{b}\t{}\t{}\t{}\t{count}",
            mask & 1,
            (mask >> 1) & 1,
            (mask >> 2) & 1
        );
    }
    println!("\nposthoc_panel\tinputs\tfree_hits\tall_edwards_median_ns\tmisses_edwards_median_ns\tfixed_hitset_speed_ceiling");
    for width in [48, 56, 60, 0] {
        let (mut count, mut hits, mut total, mut misses) = (0, 0, 0.0, 0.0);
        for (&(bits, n, arm), rows) in &data {
            if arm != 3 || (width != 0 && width != bits) {
                continue;
            }
            let mut ns: Vec<_> = rows.iter().map(|r| r.t[0]).collect();
            ns.sort_unstable();
            let t = (ns[1] + ns[2]) as f64 / 2.0;
            count += 1;
            total += t;
            if data[&(bits, n, 0)][0].source == "first_curve" {
                hits += 1;
            } else {
                misses += t;
            }
        }
        let label = if width == 0 {
            "all".into()
        } else {
            width.to_string()
        };
        println!(
            "{label}\t{count}\t{hits}\t{total:.1}\t{misses:.1}\t{:.4}",
            total / misses
        );
    }
}
