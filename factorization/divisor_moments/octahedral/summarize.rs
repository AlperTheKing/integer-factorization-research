use std::collections::{BTreeMap, BTreeSet};
use std::io::{self, BufRead};

#[derive(Clone)]
struct Row {
    pass: usize,
    slot: usize,
    source: String,
    steps: usize,
    extract_ns: u64,
    complete_ns: u64,
}

fn median(mut values: Vec<u64>) -> f64 {
    assert!(!values.is_empty());
    values.sort_unstable();
    let m = values.len() / 2;
    (values[(values.len() - 1) / 2] + values[m]) as f64 / 2.0
}

fn main() {
    let klein = std::env::args().skip(1).any(|s| s == "--klein");
    let candidate = if klein { "klein" } else { "octa" };
    let arms = [candidate, "rho", "flint"];
    let mut holdout_split = BTreeSet::new();
    let mut data: BTreeMap<(usize, u64, usize), Vec<Row>> = BTreeMap::new();
    for line in io::stdin().lock().lines().skip(1) {
        let line = line.unwrap();
        let f: Vec<_> = line.split('\t').collect();
        assert_eq!(f.len(), 11);
        let n: u64 = f[3].parse().unwrap();
        let p: u64 = f[5].parse().unwrap();
        let q: u64 = f[6].parse().unwrap();
        assert!(p < q && p * q == n);
        if klein && f[2] == "28" && p % 4 == 1 && q % 4 == 1 {
            holdout_split.insert(n);
        }
        let arm = arms.iter().position(|&s| s == f[4]).unwrap();
        let row = Row {
            pass: f[0].parse().unwrap(),
            slot: f[1].parse().unwrap(),
            source: f[7].into(),
            steps: f[8].parse().unwrap(),
            extract_ns: f[9].parse().unwrap(),
            complete_ns: f[10].parse().unwrap(),
        };
        assert!(row.complete_ns >= row.extract_ns);
        data.entry((f[2].parse().unwrap(), n, arm))
            .or_default()
            .push(row);
    }
    assert_eq!(data.len(), if klein { 192 * 3 } else { 128 * 3 });
    println!(
        "bits\tarm\tinputs\tdirect\tfallback\tmap_calls_mean\tmap_calls_median\textract_ns_mean_of_medians\tcomplete_ns_mean_of_medians"
    );
    eprintln!(
        "bits\tpass\t{candidate}/rho_extract\t{candidate}/flint_extract\trho/flint_extract\t{candidate}/rho_complete\t{candidate}/flint_complete\trho/flint_complete"
    );
    let mut groups = vec![(20, "20", false), (24, "24", false)];
    if klein {
        groups.extend([(28, "28", false), (28, "28_both_1mod4", true)]);
    }
    for (bits, label, restricted) in groups {
        let mut passes = [[[0u64; 2]; 3]; 6];
        for (arm, name) in arms.iter().enumerate() {
            let mut direct = 0;
            let mut fallback = 0;
            let mut steps = Vec::new();
            let mut extraction = 0.0;
            let mut complete = 0.0;
            for (&(size, n, method), rows) in &data {
                if size != bits || method != arm || (restricted && !holdout_split.contains(&n)) {
                    continue;
                }
                assert_eq!(rows.len(), 6);
                assert_eq!(
                    rows.iter().map(|r| r.pass).collect::<BTreeSet<_>>().len(),
                    6
                );
                for slot in 0..3 {
                    assert_eq!(rows.iter().filter(|r| r.slot == slot).count(), 2);
                }
                assert!(
                    rows.iter()
                        .all(|r| r.source == rows[0].source && r.steps == rows[0].steps)
                );
                match rows[0].source.as_str() {
                    "direct" if arm < 2 => direct += 1,
                    "fallback" if arm < 2 => fallback += 1,
                    "flint" if arm == 2 => {}
                    other => panic!("unexpected source {other}"),
                };
                steps.push(rows[0].steps as u64);
                extraction += median(rows.iter().map(|r| r.extract_ns).collect());
                complete += median(rows.iter().map(|r| r.complete_ns).collect());
                for row in rows {
                    passes[row.pass][arm][0] += row.extract_ns;
                    passes[row.pass][arm][1] += row.complete_ns;
                }
            }
            let count = steps.len();
            assert_eq!(count, if restricted { holdout_split.len() } else { 64 });
            let h = count as f64;
            let mean_steps = steps.iter().sum::<u64>() as f64 / h;
            let step_columns = if arm < 2 {
                format!(
                    "{direct}\t{fallback}\t{mean_steps:.4}\t{:.1}",
                    median(steps)
                )
            } else {
                "NA\tNA\tNA\tNA".into()
            };
            println!(
                "{label}\t{name}\t{count}\t{step_columns}\t{:.3}\t{:.3}",
                extraction / h,
                complete / h
            );
        }
        for (j, arms) in passes.iter().enumerate() {
            let ratio = |a: usize, b: usize, k: usize| arms[a][k] as f64 / arms[b][k] as f64;
            eprintln!(
                "{label}\t{j}\t{:.3}\t{:.3}\t{:.3}\t{:.3}\t{:.3}\t{:.3}",
                ratio(0, 1, 0),
                ratio(0, 2, 0),
                ratio(1, 2, 0),
                ratio(0, 1, 1),
                ratio(0, 2, 1),
                ratio(1, 2, 1)
            );
        }
    }
}
