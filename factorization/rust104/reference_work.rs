// Untimed audit for the deterministic per-polynomial worker schedules.
#[path = "src/reference.rs"]
mod reference;

use std::io::{self, BufRead};

fn main() {
    let mut lines = io::stdin().lock().lines();
    assert_eq!(
        lines.next().unwrap().unwrap(),
        "seed\tid\tbits\tn_hex\tp_hex\tq_hex"
    );
    println!("seed\tid\tbits\tn_hex\tdivisor_hex\tconsumed\tscheduled1\tscheduled2\tscheduled4\tscheduled6\tscheduled8\tscheduled18");
    for line in lines {
        let line = line.unwrap();
        let fields: Vec<_> = line.split('\t').collect();
        assert_eq!(fields.len(), 6);
        let prime = |index: usize| u128::from_str_radix(fields[index], 16).unwrap();
        let (n, p, q) = (prime(3), prime(4), prime(5));
        assert_eq!(n, p * q);
        let divisor = reference::split(n).expect("failed to split input");
        assert!(divisor == p || divisor == q);
        let mut scheduled = Vec::new();
        let mut consumed = None;
        for w in [1, 2, 4, 6, 8, 18] {
            let (d, work) = reference::split_counted(n, w);
            assert_eq!(d, Some(divisor));
            assert_eq!(work.consumed, *consumed.get_or_insert(work.consumed));
            assert!((work.consumed..work.consumed + w).contains(&work.scheduled));
            scheduled.push(work.scheduled.to_string());
        }
        println!(
            "{}\t{divisor:x}\t{}\t{}",
            fields[..4].join("\t"),
            consumed.unwrap(),
            scheduled.join("\t")
        );
    }
}
