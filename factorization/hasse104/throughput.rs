//! Frozen manifest, one pass per fresh process batch. See throughput_protocol.md.
use std::{
    env, fs,
    io::{BufWriter, Write},
    path::{Path, PathBuf},
    process::Command,
    thread,
    time::Instant,
};

const INPUT: &str = include_str!("../reference104/replication-inputs.tsv");
const HEADER: &str = "seed\tid\tbits\tn_hex\tp_hex\tq_hex";
const ORDER: [[usize; 4]; 4] = [[0, 1, 3, 2], [1, 2, 0, 3], [2, 3, 1, 0], [3, 0, 2, 1]];

struct Shard<'a> {
    path: PathBuf,
    rows: Vec<&'a str>,
}

fn prepare<'a>(dir: &Path, rows: &[&'a str], round: usize, workers: usize) -> Vec<Shard<'a>> {
    (0..workers)
        .map(|w| {
            let shard: Vec<_> = rows.iter().copied().skip(w).step_by(workers).collect();
            assert_eq!(shard.len() * workers, 132);
            let path = dir.join(format!("r{round}-w{workers}-{w}.tsv"));
            let mut out = BufWriter::new(fs::File::create(&path).unwrap());
            writeln!(out, "{HEADER}").unwrap();
            for row in &shard {
                writeln!(out, "{row}").unwrap();
            }
            out.flush().unwrap();
            Shard { path, rows: shard }
        })
        .collect()
}

fn verify(data: &[u8], shard: &Shard, rust: bool) -> [usize; 3] {
    let mut lines = std::str::from_utf8(data).unwrap().lines();
    if rust {
        let ns = lines.next().unwrap().strip_prefix("wall_ns\t").unwrap();
        assert!(ns.parse::<u128>().unwrap() > 0);
    }
    let keys: Vec<_> = lines.next().unwrap().split('\t').collect();
    let index = |name: &str| keys.iter().position(|&s| s == name).unwrap();
    let labels: Vec<_> = HEADER.split('\t').map(index).collect();
    let mut counts = [0; 3];
    for &expected in &shard.rows {
        let result: Vec<_> = lines.next().expect("missing output").split('\t').collect();
        assert_eq!(result.len(), keys.len());
        assert!(labels.iter().map(|&i| result[i]).eq(expected.split('\t')));
        let word = |name| u128::from_str_radix(result[index(name)], 16).unwrap();
        let (p, q) = (word("p_hex"), word("q_hex"));
        assert!(1 < p && p < q && p.checked_mul(q) == Some(word("n_hex")));
        let bit = |name| match result[index(name)] {
            "0" => 0,
            "1" => 1,
            _ => panic!("invalid route flag"),
        };
        if rust {
            assert_eq!(bit("prefix"), 0);
            let (brent, trial) = (bit("brent"), bit("trial"));
            assert!(trial <= brent);
            counts[0] += brent;
            counts[1] += trial;
        } else {
            assert_eq!(result[index("method")], "tifa");
            counts[2] += bit("fallback");
        }
    }
    assert!(lines.next().is_none(), "extra output");
    counts
}

fn batch(program: &Path, rust: bool, shards: &[Shard], dir: &Path) -> (u128, [usize; 3]) {
    let start = Instant::now();
    let results: Vec<_> = thread::scope(|scope| {
        let tasks: Vec<_> = shards
            .iter()
            .map(|shard| {
                scope.spawn(move || {
                    let mut cmd = Command::new(program);
                    if rust {
                        cmd.args(["serial", "direct", "1", "0"]);
                    }
                    cmd.current_dir(dir)
                        .env("OMP_NUM_THREADS", "1")
                        .env("TIFA_TUNING_DIR", dir)
                        .stdin(fs::File::open(&shard.path).unwrap())
                        .output()
                        .unwrap()
                })
            })
            .collect();
        tasks.into_iter().map(|task| task.join().unwrap()).collect()
    });
    let ns = start.elapsed().as_nanos();
    let mut counts = [0; 3];
    for (result, shard) in results.iter().zip(shards) {
        assert!(
            result.status.success() && result.stderr.is_empty(),
            "{:?}: {}",
            result.status,
            String::from_utf8_lossy(&result.stderr)
        );
        for (count, value) in counts.iter_mut().zip(verify(&result.stdout, shard, rust)) {
            *count += value;
        }
    }
    (ns, counts)
}

fn main() {
    let programs: Vec<_> = env::args_os()
        .skip(1)
        .map(|p| fs::canonicalize(p).unwrap())
        .collect();
    assert_eq!(programs.len(), 2, "throughput RUST_FACTOR104 TIFA_SERVICE");
    let mut lines = INPUT.lines();
    assert_eq!(lines.next(), Some(HEADER));
    let rows: Vec<_> = lines.collect();
    assert_eq!(rows.len(), 132);
    let dir = env::temp_dir().join(format!("factor-throughput-{}", std::process::id()));
    fs::create_dir(&dir).unwrap();
    let tuning = dir.join("tuning");
    fs::create_dir(&tuning).unwrap();
    println!("round\tposition\tengine\tworkers\tverified\tbrent\texhaustive_trial\tflint_fallback\tbatch_wall_ns\tinputs_per_s");
    for (round, order) in ORDER.iter().enumerate() {
        let mut panel = rows.clone();
        if round % 2 == 1 {
            panel.reverse();
        }
        panel.rotate_left(47 * round % 132);
        let groups = [
            prepare(&dir, &panel, round, 1),
            prepare(&dir, &panel, round, 6),
        ];
        for (position, &idx) in order.iter().enumerate() {
            let shards = &groups[idx / 2];
            let rust = idx % 2 == 0;
            let (ns, [brent, trial, flint]) = batch(&programs[idx % 2], rust, shards, &tuning);
            let name = if rust { "rust" } else { "tifa" };
            let rate = 132e9 / ns as f64;
            println!(
                "{round}\t{position}\t{name}\t{}\t132\t{brent}\t{trial}\t{flint}\t{ns}\t{rate:.3}",
                shards.len()
            );
            std::io::stdout().flush().unwrap();
        }
        for shard in groups.into_iter().flatten() {
            fs::remove_file(shard.path).unwrap();
        }
    }
    fs::remove_dir(tuning).unwrap();
    fs::remove_dir(dir).unwrap();
}
