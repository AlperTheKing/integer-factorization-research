// End-to-end process batches for two complete single-process factorization services.
use std::{
    env, fs,
    io::Write,
    path::{Path, PathBuf},
    process::{Command, Stdio},
    thread,
    time::Instant,
};

const HEADER: &str = "seed\tid\tbits\tn_hex\tp_hex\tq_hex";
const WORKERS: [usize; 6] = [1, 6, 18, 2, 8, 4];
const SHIFTS: [usize; 3] = [0, 47, 89];
const PASSES: usize = 8;

struct Case<'a> {
    fields: Vec<&'a str>,
    line: &'a str,
    n: u128,
    p: u128,
    q: u128,
}
struct Chunk {
    path: PathBuf,
    expected: Vec<usize>,
}
#[derive(Clone, Copy, PartialEq)]
enum Engine {
    Rust,
    Classical,
}
impl Engine {
    fn label(self) -> &'static str {
        match self {
            Self::Rust => "rust",
            Self::Classical => "classical",
        }
    }
}

fn freeze(rows: &[Case], dir: &Path, shift: usize, workers: usize) -> Vec<Chunk> {
    let n = rows.len();
    (0..workers)
        .map(|worker| {
            let group: Vec<_> = (worker..n)
                .step_by(workers)
                .map(|i| (i + shift) % n)
                .collect();
            assert!(!group.is_empty());
            let expected: Vec<_> = (0..PASSES).flat_map(|_| group.iter().copied()).collect();
            let path = dir.join(format!("r{shift}-w{workers}-p{worker}"));
            let mut f = std::io::BufWriter::new(fs::File::create(&path).unwrap());
            writeln!(f, "{HEADER}").unwrap();
            for &i in &expected {
                writeln!(f, "{}", rows[i].line).unwrap();
            }
            f.flush().unwrap();
            Chunk { path, expected }
        })
        .collect()
}

fn verify(data: &[u8], engine: Engine, expected: &[usize], rows: &[Case]) -> (usize, usize) {
    let mut lines = std::str::from_utf8(data).unwrap().lines();
    if engine == Engine::Rust {
        assert!(
            lines
                .next()
                .unwrap()
                .strip_prefix("wall_ns\t")
                .unwrap()
                .parse::<u128>()
                .unwrap()
                > 0
        );
    }
    let headings: Vec<_> = lines.next().unwrap().split('\t').collect();
    let field = |key: &str| headings.iter().position(|&h| h == key).unwrap();
    let p = field("p_hex");
    let q = field("q_hex");
    let meta = ["seed", "id", "bits", "n_hex"].map(field);
    let route = match engine {
        Engine::Rust => field("brent"),
        Engine::Classical => field("fallback"),
    };
    let mut fallback = 0;
    for &id in expected {
        let values: Vec<_> = lines
            .next()
            .expect("missing factor result")
            .split('\t')
            .collect();
        assert_eq!(values.len(), headings.len());
        let actual = meta.map(|i| values[i]);
        assert_eq!(actual.as_slice(), &rows[id].fields[..4]);
        let a = u128::from_str_radix(values[p], 16).unwrap();
        let b = u128::from_str_radix(values[q], 16).unwrap();
        let row = &rows[id];
        assert!(a > 1 && a < b && a.checked_mul(b) == Some(row.n));
        assert_eq!((a, b), (row.p, row.q));
        match engine {
            Engine::Classical => {
                assert_eq!(values[field("method")], "classic");
                assert_eq!(values[field("rep")], "0");
            }
            Engine::Rust => {
                assert_eq!(values[field("prefix")], "0");
                assert!(values[field("trial")] == "0" || values[route] == "1");
            }
        }
        let f: usize = values[route].parse().unwrap();
        assert!(f <= 1);
        fallback += f;
    }
    assert!(lines.next().is_none());
    (expected.len(), fallback)
}

fn batch(program: &Path, engine: Engine, chunks: &[Chunk], rows: &[Case]) -> (u128, usize, usize) {
    let start = Instant::now();
    let (count, fallback) = thread::scope(|scope| {
        let threads: Vec<_> = chunks
            .iter()
            .map(|chunk| {
                scope.spawn(move || {
                    let args: &[&str] = match engine {
                        Engine::Rust => &["serial", "direct", "1", "0"],
                        Engine::Classical => &["--once", "1"],
                    };
                    let output = Command::new(program)
                        .args(args)
                        .stdin(fs::File::open(&chunk.path).unwrap())
                        .stdout(Stdio::piped())
                        .stderr(Stdio::piped())
                        .output()
                        .unwrap();
                    assert!(
                        output.status.success(),
                        "{:?}: {}",
                        output.status,
                        String::from_utf8_lossy(&output.stderr)
                    );
                    assert!(
                        output.stderr.is_empty(),
                        "unexpected stderr: {}",
                        String::from_utf8_lossy(&output.stderr)
                    );
                    verify(&output.stdout, engine, &chunk.expected, rows)
                })
            })
            .collect();
        let (mut count, mut fallback) = (0, 0);
        for t in threads {
            let (n, f) = t.join().unwrap();
            count += n;
            fallback += f;
        }
        (count, fallback)
    });
    let ns = start.elapsed().as_nanos();
    assert_eq!(count, rows.len() * PASSES);
    (ns, count, fallback)
}

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    assert_eq!(
        args.len(),
        3,
        "worker_control RUST_CLI CLASSICAL_BENCH REPLICATION_MANIFEST"
    );
    let programs = [Path::new(&args[0]), Path::new(&args[1])];
    let manifest = fs::read_to_string(&args[2]).unwrap();
    let mut lines = manifest.lines();
    assert_eq!(lines.next(), Some(HEADER));
    let rows: Vec<_> = lines
        .map(|line| {
            let fields: Vec<_> = line.split('\t').collect();
            assert_eq!(fields.len(), 6);
            let (n, p, q) = (fields[3], fields[4], fields[5]);
            let (n, p, q) = [n, p, q]
                .map(|s| u128::from_str_radix(s, 16).unwrap())
                .into();
            assert!(p > 1 && p < q && p * q == n);
            Case {
                fields,
                line,
                n,
                p,
                q,
            }
        })
        .collect();
    assert_eq!(rows.len(), 132);
    for (i, r) in rows.iter().enumerate() {
        assert_eq!(r.fields[0], if i < 66 { "106003" } else { "106019" });
        assert_eq!(r.fields[1].parse::<usize>().unwrap(), i % 66);
        assert_eq!(r.n.ilog2() as usize + 1, 72 + i % 33);
    }
    let tmp = env::temp_dir().join(format!("asal-worker-control-{}", std::process::id()));
    fs::create_dir(&tmp).unwrap();
    println!(
        "rep\trotation\tworkers\torder\tengine\tpasses\tverified\tfallback\twall_ns\toutputs_s"
    );
    for (rep, &shift) in SHIFTS.iter().enumerate() {
        for position in 0..WORKERS.len() {
            let w = WORKERS[(if rep == 1 {
                WORKERS.len() - 1 - position
            } else {
                position
            } + 2 * rep)
                % WORKERS.len()];
            let chunks = freeze(&rows, &tmp, shift, w);
            let mut seen = vec![0; rows.len()];
            for chunk in &chunks {
                for &i in &chunk.expected {
                    seen[i] += 1;
                }
            }
            assert!(seen.iter().all(|&count| count == PASSES));
            for order in 0..2 {
                let index = (position + rep + order) % 2;
                let engine = [Engine::Rust, Engine::Classical][index];
                let (ns, verified, fallback) = batch(programs[index], engine, &chunks, &rows);
                println!("{rep}\t{shift}\t{w}\t{order}\t{}\t{PASSES}\t{verified}\t{fallback}\t{ns}\t{:.3}",engine.label(),1e9*verified as f64/ns as f64);
                std::io::stdout().flush().unwrap();
            }
            for c in chunks {
                fs::remove_file(c.path).unwrap();
            }
        }
    }
    fs::remove_dir(tmp).unwrap();
}
