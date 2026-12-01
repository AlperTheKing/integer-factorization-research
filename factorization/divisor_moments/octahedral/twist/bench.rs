#[allow(dead_code)]
mod twist;
#[allow(dead_code)]
mod common {
    include!("../bench.rs");

    pub(super) fn cases(path: &str) -> Vec<(u64, [u64; 2])> {
        load_cases(&std::fs::read_to_string(path).unwrap())
            .into_iter()
            .filter(|c| c.bits == 28)
            .map(|c| (c.n, c.factors))
            .collect()
    }
    pub(super) fn evaluate(arm: usize, n: u64) -> ([u64; 2], &'static str, usize) {
        if arm != 0 {
            let r = extract(arm - 1, n);
            return (r.factors, r.source, r.steps);
        }
        let (d, steps) = super::twist::try_twist(n);
        match d {
            Some(f) => {
                assert!(f > 1 && f < n && n.is_multiple_of(f));
                (ordered(f, n / f), "direct", steps)
            }
            None => (flint(n), "fallback", steps),
        }
    }
    pub(super) fn check(n: u64, pair: [u64; 2]) {
        verify(n, pair);
    }
}

#[cfg(not(feature = "klein"))]
compile_error!("Build with --cfg 'feature=\"klein\"' for the classical Klein control.");

use std::hint::black_box;
use std::io::{BufWriter, Write};
use std::time::Instant;

const ORDERS: [[usize; 4]; 8] = [
    [0, 1, 3, 2],
    [1, 2, 0, 3],
    [2, 3, 1, 0],
    [3, 0, 2, 1],
    [0, 2, 3, 1],
    [2, 1, 0, 3],
    [1, 3, 2, 0],
    [3, 0, 1, 2],
];

fn main() {
    let cases = common::cases(&std::env::args().nth(1).expect("manifest"));
    assert_eq!(cases.len(), 64);
    for arm in 0..4 {
        let n = 1009 * 1013;
        common::check(n, common::evaluate(arm, black_box(n)).0);
    }
    let mut rows = Vec::with_capacity(8 * 64 * 4);
    for pass in 0..8 {
        for k in 0..64 {
            let idx = (37 * k + 11 * pass) % 64;
            let (n, factors) = cases[idx];
            for (slot, arm) in ORDERS[(pass + idx) % 8].into_iter().enumerate() {
                let start = Instant::now();
                let (pair, source, steps) =
                    black_box(common::evaluate(black_box(arm), black_box(n)));
                let extract = start.elapsed().as_nanos();
                common::check(black_box(n), black_box(pair));
                let total = start.elapsed().as_nanos();
                assert_eq!(pair, factors);
                rows.push((pass, slot, n, arm, pair, source, steps, extract, total));
            }
        }
    }
    let mut out = BufWriter::new(std::io::stdout().lock());
    writeln!(
        out,
        "pass\tslot\tn\tarm\tp\tq\tsource\tsteps\textract_ns\tcomplete_ns\tselection"
    )
    .unwrap();
    for (pass, slot, n, arm, [p, q], source, steps, extract, total) in rows {
        let name = ["twist", "klein", "rho", "flint"][arm];
        let sel = match twist::select(n) {
            twist::Selection::Chart(a) => {
                let residues = [p, q].map(|r| (1..r).any(|x| (x * x + a * a + 1) % r == 0));
                assert_ne!(residues[0], residues[1]);
                a.to_string()
            }
            twist::Selection::Classical => "klein".into(),
            twist::Selection::Factor(_) => "factor".into(),
        };
        writeln!(
            out,
            "{pass}\t{slot}\t{n}\t{name}\t{p}\t{q}\t{source}\t{steps}\t{extract}\t{total}\t{sel}"
        )
        .unwrap();
    }
}
