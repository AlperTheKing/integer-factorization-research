// Fit two input-blind, fixed curve caps to matched training observations.
use std::collections::{BTreeMap, BTreeSet};
use std::process::Command;

const STOCK: [&str; 3] = ["vo_default", "tifa", "msiqs"];
const HYBRIDS: [&str; 5] = ["join0", "join2", "join4", "join7", "join11"];
const WIDTHS: [u16; 6] = [18, 28, 38, 48, 58, 65];
const RAW: &str = "bench/train.tsv.gz";
const SUMMARY: &str = "bench/summary-train.tsv";

fn command(program: &str, args: &[&str]) -> String {
    let result = Command::new(program).args(args).output().expect(program);
    assert!(result.status.success(), "{} failed", program);
    String::from_utf8(result.stdout).unwrap()
}

fn sha256(path: &str) -> String {
    command("shasum", &["-a", "256", path])
        .split_whitespace()
        .next()
        .unwrap()
        .to_owned()
}

#[derive(Clone, Copy)]
struct Ratio(u128, u128);

impl Ratio {
    fn cmp(self, rhs: Self) -> std::cmp::Ordering {
        (self.0 * rhs.1).cmp(&(rhs.0 * self.1))
    }
}

fn main() {
    let raw = command("gzip", &["-dc", RAW]);
    let mut lines = raw.lines();
    let header: Vec<_> = lines.next().unwrap().split('\t').collect();
    let column = |name| header.iter().position(|&s| s == name).expect(name);
    let (id, width, arm, rep, time, ok) = (
        column("idx"),
        column("width"),
        column("arm"),
        column("rep"),
        column("service_ns"),
        column("ok"),
    );
    let mut calls = BTreeMap::new();
    let mut inputs = BTreeSet::new();
    for line in lines {
        let r: Vec<_> = line.split('\t').collect();
        let idx = r[id].parse::<u16>().unwrap();
        let w = r[width].parse::<u16>().unwrap();
        let repetition = r[rep].parse::<usize>().unwrap();
        let ns = r[time].parse::<u64>().unwrap();
        assert!(idx > 0 && idx <= 60 && WIDTHS.contains(&w) && repetition < 4);
        assert!(STOCK.contains(&r[arm]) || HYBRIDS.contains(&r[arm]));
        assert!(r[ok] == "1" && ns > 0);
        let times = calls.entry((w, idx, r[arm])).or_insert([0_u64; 4]);
        assert_eq!(times[repetition], 0);
        times[repetition] = ns;
        inputs.insert((w, idx));
    }
    assert_eq!(calls.len(), 60 * 8);
    assert_eq!(inputs.len(), 60);
    let mut totals = BTreeMap::new();
    for ((w, _, arm), mut v) in calls {
        v.sort_unstable();
        assert!(v[0] > 0);
        // Twice the median keeps half-nanosecond ties exact.
        *totals.entry((w, arm)).or_insert(0_u128) += u128::from(v[1]) + u128::from(v[2]);
    }
    for w in WIDTHS {
        assert_eq!(inputs.iter().filter(|(width, _)| *width == w).count(), 10);
    }
    let mean_key = |arm: &str| WIDTHS.iter().map(|&w| totals[&(w, arm)]).sum::<u128>();
    let regret = |arm: &str| {
        WIDTHS
            .iter()
            .map(|&w| {
                let reference = STOCK.iter().map(|&b| totals[&(w, b)]).min().unwrap();
                Ratio(totals[&(w, arm)], reference)
            })
            .max_by(|a, b| a.cmp(*b))
            .unwrap()
    };
    let primary = HYBRIDS.iter().min_by_key(|&&a| mean_key(a)).unwrap();
    let robust = HYBRIDS
        .iter()
        .min_by(|&&a, &&b| regret(a).cmp(regret(b)))
        .unwrap();
    println!("{{");
    println!("  \"train_raw_sha256\": \"{}\",", sha256(RAW));
    println!("  \"train_summary_sha256\": \"{}\",", sha256(SUMMARY));
    println!("  \"primary\": \"{primary}\",");
    println!("  \"robust\": \"{robust}\"");
    println!("}}");
}
