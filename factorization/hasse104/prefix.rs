//! Size-matched diagnostic. The prefix worker receives only N on stdin.
use std::collections::HashMap;
use std::hint::black_box;
use std::io::{self, BufRead, Write};
use std::process::{Command, Stdio};
use std::time::Instant;

const LIMIT: u64 = 1024;
const HEADER: &str = "seed\tid\tbits\tn_hex\tp_hex\tq_hex";
type Orbit = (u64, u64, u64);

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

// Same enumeration and representation as class_direct::conjugate_orbits,
// widening n, c and the gcd to hold the 72–104-bit inputs.
fn prefix(n: u128) -> Vec<Orbit> {
    let mut forms = Vec::new();
    let mut a = 1u64;
    while a <= LIMIT && 3 * (a as u128).pow(2) <= 4 * n {
        for b in (0..=a).step_by(2) {
            let ac = n + (b as u128 / 2).pow(2);
            if ac % a as u128 != 0 {
                continue;
            }
            let c = ac / a as u128;
            if a as u128 <= c && gcd(gcd(a as u128, b as u128), c) == 1 {
                let multiplicity = if b == 0 || b == a || a as u128 == c {
                    1
                } else {
                    2
                };
                forms.push((a, b, multiplicity));
            }
        }
        a += 1;
    }
    forms
}

// Independent congruence enumeration. Generate the square residues for each
// a by first differences, counting both signed b before folding conjugates.
// For each candidate verify the discriminant and primitivity in the integers.
fn independently_count(n: u128) -> Vec<Orbit> {
    let mut forms = Vec::new();
    for a in 1..=LIMIT {
        let half = (a / 2) as i64;
        let wanted = (a as u128 - n % a as u128) as u64 % a;
        let mut square = (half * half) as u64 % a;
        let mut signed_hits = Vec::new();
        for k in -half..=half {
            if square == wanted {
                let b = 2 * k;
                let c = (n + (k * k) as u128) / a as u128;
                assert_eq!(4 * a as u128 * c - (b * b) as u128, 4 * n);
                if c >= a as u128
                    && !(b < 0 && (b.unsigned_abs() == a || c == a as u128))
                    && gcd(gcd(c, a as u128), b.unsigned_abs() as u128) == 1
                {
                    signed_hits.push(b.unsigned_abs());
                }
            }
            let delta = (2 * k + 1).rem_euclid(a as i64) as u64;
            square = (square + delta) % a;
        }
        signed_hits.sort_unstable();
        for b in signed_hits {
            if let Some((last_a, last_b, count)) = forms.last_mut() {
                if (*last_a, *last_b) == (a, b) {
                    *count += 1;
                    continue;
                }
            }
            forms.push((a, b, 1));
        }
    }
    forms
}

fn checksum(forms: &[Orbit]) -> u64 {
    let mut hash = 14695981039346656037u64;
    for &(a, b, m) in forms {
        for word in [a, b, m] {
            hash = (hash ^ word).wrapping_mul(1099511628211);
        }
    }
    hash
}

#[cfg(target_os = "macos")]
fn thread_ns() -> u64 {
    #[repr(C)]
    struct Timespec {
        sec: i64,
        nsec: i64,
    }
    extern "C" {
        fn clock_gettime(id: i32, ts: *mut Timespec) -> i32;
    }
    let mut ts = Timespec { sec: 0, nsec: 0 };
    assert_eq!(unsafe { clock_gettime(16, &mut ts) }, 0);
    ts.sec as u64 * 1_000_000_000 + ts.nsec as u64
}

fn worker() {
    println!("n_hex\torbits\tdegree\tchecksum\twall_ns\tcpu_ns");
    for line in io::stdin().lock().lines() {
        let hex = line.unwrap();
        let n = u128::from_str_radix(&hex, 16).unwrap();
        assert!(n.ilog2() + 1 <= 104);
        let cpu = thread_ns();
        let wall = Instant::now();
        let forms = black_box(prefix(black_box(n)));
        let wall = wall.elapsed().as_nanos();
        let cpu = thread_ns() - cpu;
        println!(
            "{hex}\t{}\t{}\t{:016x}\t{wall}\t{cpu}",
            forms.len(),
            forms.iter().map(|f| f.2).sum::<u64>(),
            checksum(&forms)
        );
    }
}

fn service(path: &str, args: &[&str], payload: &str) -> String {
    let mut process = Command::new(path)
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    process
        .stdin
        .take()
        .unwrap()
        .write_all(payload.as_bytes())
        .unwrap();
    let output = process.wait_with_output().unwrap();
    assert!(output.status.success(), "{path} failed");
    String::from_utf8(output.stdout).unwrap()
}

fn bench(manifest: &str, classic: &str, tiny: &str) {
    let contents = std::fs::read_to_string(manifest).unwrap();
    let mut lines = contents.lines();
    assert_eq!(lines.next(), Some(HEADER));
    let panel: Vec<_> = lines.collect();
    assert_eq!(panel.len(), 132);
    let self_path = std::env::current_exe().unwrap();
    let orders = [
        ["prefix", "classic", "tiny"],
        ["tiny", "classic", "prefix"],
        ["classic", "tiny", "prefix"],
        ["prefix", "tiny", "classic"],
        ["tiny", "prefix", "classic"],
        ["classic", "prefix", "tiny"],
    ];
    println!("round\tslot\tseq\tengine\tseed\tid\tbits\tn_hex\torbits\tdegree\tchecksum\tfallback\twall_ns\tcpu_ns");
    for (round, methods) in orders.iter().enumerate() {
        let mut rows = panel.clone();
        if round % 2 != 0 {
            rows.reverse();
        }
        rows.rotate_left(round * 47 % panel.len());
        let labelled = format!("{HEADER}\n{}\n", rows.join("\n"));
        let hex: Vec<_> = rows.iter().map(|r| r.split('\t').nth(3).unwrap()).collect();
        let unlabelled = format!("{}\n", hex.join("\n"));
        for (slot, engine) in methods.iter().enumerate() {
            let result = match *engine {
                "prefix" => service(self_path.to_str().unwrap(), &["worker"], &unlabelled),
                "classic" => service(classic, &["--once", "1"], &labelled),
                _ => service(tiny, &[], &labelled),
            };
            let mut data = result.lines();
            let labels: Vec<_> = data.next().unwrap().split('\t').collect();
            let records: Vec<_> = data.collect();
            assert_eq!(records.len(), rows.len());
            for (seq, record) in records.iter().enumerate() {
                let out: HashMap<_, _> = labels.iter().copied().zip(record.split('\t')).collect();
                let v: Vec<_> = rows[seq].split('\t').collect();
                assert_eq!(out["n_hex"], v[3]);
                let mut detail = ["-"; 4];
                if *engine == "prefix" {
                    detail[..3].copy_from_slice(&[out["orbits"], out["degree"], out["checksum"]]);
                } else {
                    assert_eq!(
                        (out["method"], out["p_hex"], out["q_hex"]),
                        (*engine, v[4], v[5])
                    );
                    detail[3] = out["fallback"];
                }
                println!(
                    "{round}\t{slot}\t{seq}\t{engine}\t{}\t{}\t{}\t{}",
                    v[..4].join("\t"),
                    detail.join("\t"),
                    out["wall_ns"],
                    out["cpu_ns"]
                );
            }
        }
    }
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    match args.get(1).map(String::as_str) {
        Some("worker") => worker(),
        Some("verify") if args.len() == 3 => {
            let panel = std::fs::read_to_string(&args[2]).unwrap();
            println!("n_hex\torbits\tdegree\tchecksum");
            for row in panel.lines().skip(1) {
                let hex = row.split('\t').nth(3).unwrap();
                let n = u128::from_str_radix(hex, 16).unwrap();
                let oracle = independently_count(n);
                assert_eq!(prefix(n), oracle);
                println!(
                    "{hex}\t{}\t{}\t{:016x}",
                    oracle.len(),
                    oracle.iter().map(|f| f.2).sum::<u64>(),
                    checksum(&oracle)
                );
            }
        }
        Some("bench") if args.len() == 5 => bench(&args[2], &args[3], &args[4]),
        _ => panic!("usage: prefix verify MANIFEST | bench MANIFEST CLASSICAL TINY"),
    }
}
