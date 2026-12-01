use std::collections::{BTreeMap, BTreeSet};
use std::fs;

struct Row {
    pass: usize,
    n: u64,
    name: String,
    direct: bool,
    steps: u64,
    extract: u64,
    total: u64,
}

fn median(v: &mut [u64]) -> f64 {
    v.sort_unstable();
    (v[(v.len() - 1) / 2] as f64 + v[v.len() / 2] as f64) / 2.0
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    let mut refs = BTreeMap::new();
    for row in fs::read_to_string(&args[1]).unwrap().lines().skip(1) {
        let v: Vec<u64> = row.split('\t').map(|s| s.parse().unwrap()).collect();
        let (bits, n, p, q) = (v[0], v[1], v[2], v[3]);
        assert!(p < q && p * q == n && u64::from(n.ilog2() + 1) == bits);
        for a in [p, q] {
            assert!(a >= 2 && (2..=a.isqrt()).all(|i| a % i != 0));
        }
        assert!(refs.insert(n, (bits, p, q)).is_none());
    }
    assert_eq!(refs.len(), 144);
    let mut bins = BTreeMap::<u64, Vec<Row>>::new();
    let mut slots = BTreeMap::new();
    let mut seen = BTreeSet::new();
    for line in fs::read_to_string(&args[2]).unwrap().lines().skip(1) {
        let v: Vec<&str> = line.split('\t').collect();
        let read = |i: usize| v[i].parse::<u64>().unwrap();
        let (bits, n, p, q) = (read(2), read(3), read(5), read(6));
        assert_eq!(refs.get(&n), Some(&(bits, p, q)));
        let pass = read(0) as usize;
        assert!(pass < 3 && read(1) < 4 && read(9) <= read(10));
        assert!(seen.insert((pass, n, v[4].to_string())));
        *slots
            .entry((bits, pass, read(1), v[4].to_string()))
            .or_insert(0usize) += 1;
        bins.entry(bits).or_default().push(Row {
            pass,
            n,
            name: v[4].into(),
            direct: v[7] == "direct",
            steps: read(8),
            extract: read(9),
            total: read(10),
        });
    }
    assert_eq!(seen.len(), 3 * 144 * 4);
    assert_eq!(slots.len(), 3 * 3 * 4 * 4);
    assert!(slots.values().all(|&v| v == 12));
    println!("bits\tarm\tdirect\tmean_steps\tmedian_steps\tmean_median_extract_us\tmean_median_total_us\tpass_1_total_us\tpass_2_total_us\tpass_3_total_us");
    for (bits, rows) in bins {
        for name in ["klein", "rho", "flint", "edwards"] {
            let mut by_n: BTreeMap<u64, Vec<&Row>> = BTreeMap::new();
            for r in rows.iter().filter(|r| r.name == name) {
                by_n.entry(r.n).or_default().push(r);
            }
            assert_eq!(by_n.len(), 48);
            let mut ext = 0.0;
            let mut total = 0.0;
            let mut direct = 0;
            let mut steps = Vec::new();
            let mut passes = [0u64; 3];
            for group in by_n.values() {
                assert_eq!(group.len(), 3);
                assert!(group
                    .iter()
                    .all(|r| r.steps == group[0].steps && r.direct == group[0].direct));
                direct += usize::from(group[0].direct);
                steps.push(group[0].steps);
                ext += median(&mut group.iter().map(|r| r.extract).collect::<Vec<_>>());
                total += median(&mut group.iter().map(|r| r.total).collect::<Vec<_>>());
                for r in group {
                    passes[r.pass] += r.total;
                }
            }
            let mean = steps.iter().sum::<u64>() as f64 / 48.0;
            let [p0, p1, p2] = passes.map(|t| t as f64 / 48000.0);
            println!(
                "{bits}\t{name}\t{}\t{mean:.2}\t{:.1}\t{:.3}\t{:.3}\t{p0:.3}\t{p1:.3}\t{p2:.3}",
                if name == "flint" {
                    "-".into()
                } else {
                    direct.to_string()
                },
                median(&mut steps),
                ext / 48000.0,
                total / 48000.0
            );
        }
    }
}
