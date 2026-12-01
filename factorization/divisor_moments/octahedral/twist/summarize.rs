use std::collections::{BTreeMap, BTreeSet};
use std::io::{self, BufRead};

const ARMS: [&str; 4] = ["twist", "klein", "rho", "flint"];
struct Row {
    pass: usize,
    slot: usize,
    direct: bool,
    steps: u64,
    ns: [u64; 2],
}
fn median(mut v: Vec<u64>) -> f64 {
    v.sort_unstable();
    let m = v.len() / 2;
    (v[m] + v[(v.len() - 1) / 2]) as f64 / 2.0
}
fn main() {
    let mut data: BTreeMap<(u64, usize), Vec<Row>> = BTreeMap::new();
    let mut selected = BTreeMap::new();
    for line in io::stdin().lock().lines().skip(1) {
        let line = line.unwrap();
        let f: Vec<_> = line.split('\t').collect();
        let pass = f[0].parse().unwrap();
        let slot = f[1].parse().unwrap();
        let n = f[2].parse().unwrap();
        let arm = ARMS.iter().position(|&x| x == f[3]).unwrap();
        let p: u64 = f[4].parse().unwrap();
        let q: u64 = f[5].parse().unwrap();
        assert!(p < q && p * q == n);
        if pass == 0 && arm == 0 {
            *selected.entry(f[10].to_owned()).or_insert(0) += 1;
        }
        let row = Row {
            pass,
            slot,
            direct: f[6] == "direct",
            steps: f[7].parse().unwrap(),
            ns: [f[8].parse().unwrap(), f[9].parse().unwrap()],
        };
        assert!(row.ns[1] >= row.ns[0]);
        data.entry((n, arm)).or_default().push(row);
    }
    assert_eq!(data.len(), 64 * 4);
    let mut sums = [[[0u64; 2]; 4]; 8];
    println!(
        "arm\tinputs\tdirect\tfallback\tsteps_mean\tsteps_median\textract_ns_mean_of_medians\tcomplete_ns_mean_of_medians"
    );
    for (arm, name) in ARMS.iter().enumerate() {
        let mut hits = 0;
        let mut steps = Vec::new();
        let mut times = [0.0; 2];
        for (&(_, a), rows) in &data {
            if a != arm {
                continue;
            }
            assert_eq!(rows.len(), 8);
            assert_eq!(
                rows.iter().map(|r| r.pass).collect::<BTreeSet<_>>().len(),
                8
            );
            for slot in 0..4 {
                assert_eq!(rows.iter().filter(|r| r.slot == slot).count(), 2);
            }
            assert!(
                rows.iter()
                    .all(|x| x.steps == rows[0].steps && x.direct == rows[0].direct)
            );
            hits += usize::from(rows[0].direct);
            steps.push(rows[0].steps);
            for (which, total) in times.iter_mut().enumerate() {
                *total += median(rows.iter().map(|r| r.ns[which]).collect());
                for r in rows {
                    sums[r.pass][arm][which] += r.ns[which];
                }
            }
        }
        assert_eq!(steps.len(), 64);
        let counts = if arm == 3 {
            "NA\tNA\tNA\tNA".into()
        } else {
            format!(
                "{hits}\t{}\t{:.4}\t{:.1}",
                64 - hits,
                steps.iter().sum::<u64>() as f64 / 64.0,
                median(steps)
            )
        };
        println!(
            "{name}\t64\t{counts}\t{:.3}\t{:.3}",
            times[0] / 64.0,
            times[1] / 64.0
        );
    }
    eprintln!(
        "pass\ttwist/klein_extract\ttwist/rho_extract\ttwist/flint_extract\ttwist/klein_complete\ttwist/rho_complete\ttwist/flint_complete"
    );
    for (pass, totals) in sums.iter().enumerate() {
        let ratios: Vec<_> = (0..2)
            .flat_map(|w| {
                (1..4).map(move |arm| format!("{:.3}", totals[0][w] as f64 / totals[arm][w] as f64))
            })
            .collect();
        eprintln!("{pass}\t{}", ratios.join("\t"));
    }
    assert_eq!(selected.values().sum::<usize>(), 64);
}
