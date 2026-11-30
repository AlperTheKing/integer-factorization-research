// Collect the established C MPQS benchmark's own single-thread clock on the
// Rust panel. This executable is separate from the Rust factorization crate.
use std::collections::{BTreeMap, BTreeSet};
use std::env;
use std::fs;
use std::io::{Read, Write};
use std::process::{Command, Stdio};

fn main() {
    let args: Vec<_> = env::args().collect();
    assert_eq!(
        args.len(),
        3,
        "usage: external_control NATIVE_BENCH INPUTS_TSV"
    );
    let panel = fs::read_to_string(&args[2]).unwrap();
    let mut lines = panel.lines();
    let header = lines.next().unwrap();
    let rows: Vec<_> = lines.collect();
    assert_eq!(rows.len(), 132);
    let sample: Vec<Vec<_>> = rows.iter().map(|x| x.split('\t').collect()).collect();
    for r in &sample {
        let n = u128::from_str_radix(r[3], 16).unwrap();
        let p = u128::from_str_radix(r[4], 16).unwrap();
        let q = u128::from_str_radix(r[5], 16).unwrap();
        assert!(p < q && p * q == n);
    }
    let mut schedule = Vec::new();
    for width in ["80", "104"] {
        schedule.push(sample.iter().position(|r| r[2] == width).unwrap());
    }
    for rep in 0..9 {
        for j in 0..rows.len() {
            let position = if rep % 2 == 0 { j } else { rows.len() - 1 - j };
            schedule.push((position + 17 * rep) % rows.len());
        }
    }
    let mut input = String::from(header);
    input.push('\n');
    for &i in &schedule {
        input.push_str(rows[i]);
        input.push('\n');
    }
    let mut child = Command::new(&args[1])
        .args(["--once", "1"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let mut pipe = child.stdin.take().unwrap();
    let feed = std::thread::spawn(move || pipe.write_all(input.as_bytes()).unwrap());
    let mut output = String::new();
    child
        .stdout
        .take()
        .unwrap()
        .read_to_string(&mut output)
        .unwrap();
    feed.join().unwrap();
    assert!(child.wait().unwrap().success());
    let mut records = output.lines();
    let fields: BTreeMap<_, _> = records
        .next()
        .unwrap()
        .split('\t')
        .enumerate()
        .map(|(i, field)| (field, i))
        .collect();
    let mut observations = BTreeSet::new();
    println!("rep\tseed\tid\tbits\tn_hex\tflint_fallback\twall_ns\tcpu_ns");
    for (step, i) in schedule.iter().enumerate() {
        let record: Vec<_> = records.next().unwrap().split('\t').collect();
        let get = |name: &str| record[*fields.get(name).unwrap()];
        let expected = &sample[*i];
        assert_eq!(get("n_hex"), expected[3]);
        assert_eq!(get("p_hex"), expected[4]);
        assert_eq!(get("q_hex"), expected[5]);
        assert_eq!(get("method"), "classic");
        if step >= 2 {
            let rep = (step - 2) / rows.len();
            assert!(observations.insert((rep, *i)));
            println!(
                "{rep}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
                expected[0],
                expected[1],
                expected[2],
                expected[3],
                get("fallback"),
                get("wall_ns"),
                get("cpu_ns")
            );
        }
    }
    assert_eq!(observations.len(), 9 * rows.len());
    assert!(records.next().is_none());
}
