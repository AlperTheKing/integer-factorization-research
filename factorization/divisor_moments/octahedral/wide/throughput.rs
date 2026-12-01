use std::collections::BTreeMap;
use std::fs;
use std::io::{self, BufRead, BufReader, Write};
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::time::Instant;

#[allow(dead_code)]
mod serial {
    include!("bench.rs");
    pub fn job(n: u64, arm: usize) -> [u64; 2] {
        let pair = extract(black_box(n), black_box(arm)).0;
        verify(black_box(n), black_box(pair));
        pair
    }
}

const NAMES: [&str; 4] = ["klein", "rho", "flint", "edwards"];

fn worker(input: &str) {
    let cases: Vec<u64> = fs::read_to_string(input)
        .unwrap()
        .lines()
        .skip(1)
        .map(|l| l.split_once('\t').unwrap().1.parse().unwrap())
        .collect();
    assert_eq!(cases.len(), 144);
    for arm in 0..4 {
        serial::job(1009 * 1013, arm);
    }
    let mut output = io::BufWriter::new(io::stdout().lock());
    writeln!(output, "ready").unwrap();
    output.flush().unwrap();
    let mut completed: Vec<(u64, [u64; 2])> = Vec::with_capacity(144);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        if line == "quit" {
            break;
        }
        if line == "audit" {
            for &(n, [p, q]) in &completed {
                writeln!(output, "{n} {p} {q}").unwrap();
            }
            writeln!(output, "end").unwrap();
        } else {
            let v: Vec<usize> = line
                .split_ascii_whitespace()
                .map(|s| s.parse().unwrap())
                .collect();
            let [pass, arm, workers, id] = v[..] else {
                panic!("bad worker command")
            };
            completed.clear();
            for k in (id..cases.len()).step_by(workers) {
                let n = cases[(37 * k + 11 * pass) % cases.len()];
                let pair = serial::job(n, arm);
                completed.push((n, pair));
            }
            writeln!(output, "done").unwrap();
        }
        output.flush().unwrap();
    }
}

struct Worker {
    child: Child,
    pipe: ChildStdin,
    result: BufReader<ChildStdout>,
}
impl Worker {
    fn spawn(input: &str) -> Self {
        let mut child = Command::new(std::env::current_exe().unwrap())
            .args(["worker", input])
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        let pipe = child.stdin.take().unwrap();
        let result = BufReader::new(child.stdout.take().unwrap());
        Self {
            child,
            pipe,
            result,
        }
    }
    fn send(&mut self, cmd: &str) {
        writeln!(self.pipe, "{cmd}").unwrap();
        self.pipe.flush().unwrap();
    }
    fn read(&mut self) -> String {
        let mut line = String::new();
        assert!(self.result.read_line(&mut line).unwrap() > 0);
        line.trim_end().to_string()
    }
}

fn bench(input: &str, labels: &str) {
    let mut expected = BTreeMap::new();
    for l in fs::read_to_string(labels).unwrap().lines().skip(1) {
        let v: Vec<u64> = l.split('\t').map(|s| s.parse().unwrap()).collect();
        assert!(expected.insert(v[1], [v[2], v[3]]).is_none());
    }
    assert_eq!(expected.len(), 144);
    let mut pool = [Worker::spawn(input), Worker::spawn(input)];
    for w in &mut pool {
        assert_eq!(w.read(), "ready");
    }
    let original = [0usize, 3, 4, 7, 2, 5, 6, 1];
    let mut rows = Vec::new();
    for pass in 0..3 {
        let mut order = original;
        if pass == 1 {
            order.reverse();
        }
        if pass == 2 {
            order.rotate_left(3);
        }
        for (slot, case) in order.into_iter().enumerate() {
            let arm = case / 2;
            let workers = 1 + case % 2;
            let active: Vec<_> = if workers == 1 {
                vec![(pass + arm) % 2]
            } else {
                vec![0, 1]
            };
            let commands: Vec<_> = (0..workers)
                .map(|id| format!("{pass} {arm} {workers} {id}"))
                .collect();
            let start = Instant::now();
            for (&id, cmd) in active.iter().zip(&commands) {
                pool[id].send(cmd);
            }
            for &id in &active {
                assert_eq!(pool[id].read(), "done");
            }
            let ns = start.elapsed().as_nanos();
            let mut actual = BTreeMap::new();
            for &id in &active {
                pool[id].send("audit");
                loop {
                    let line = pool[id].read();
                    if line == "end" {
                        break;
                    }
                    let v: Vec<u64> = line
                        .split_ascii_whitespace()
                        .map(|s| s.parse().unwrap())
                        .collect();
                    assert!(actual.insert(v[0], [v[1], v[2]]).is_none());
                }
            }
            assert_eq!(actual, expected);
            rows.push((pass, slot, arm, workers, ns));
        }
    }
    for w in &mut pool {
        w.send("quit");
        assert!(w.child.wait().unwrap().success());
    }
    println!("pass\tslot\tarm\tworkers\tinputs\twall_ns");
    for (pass, slot, arm, workers, ns) in rows {
        println!("{pass}\t{slot}\t{}\t{workers}\t144\t{ns}", NAMES[arm]);
    }
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    match args[1].as_str() {
        "worker" => worker(&args[2]),
        "bench" => bench(&args[2], &args[3]),
        _ => panic!("expected bench inputs.tsv labels.tsv"),
    }
}
