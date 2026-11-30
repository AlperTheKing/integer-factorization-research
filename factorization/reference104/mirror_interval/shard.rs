//! Exact chronological GF(2) elimination with independent private-column stages.
use std::hint::black_box;
use std::io::{self, Read};
use std::thread;
use std::time::Instant;

const MAX_COL: usize = 131071;

struct Row {
    pos: usize,
    side: usize,
    bit: bool,
    cols: Vec<usize>,
}

struct Case {
    n: String,
    width: u32,
    rows: Vec<Row>,
}

fn read() -> Vec<Case> {
    let mut buf = String::new();
    io::stdin().read_to_string(&mut buf).unwrap();
    let mut cases = Vec::new();
    let mut inside = false;
    for line in buf.lines() {
        let mut f = line.split_whitespace();
        match f.next().unwrap() {
            "C" => {
                assert!(!inside);
                inside = true;
                cases.push(Case {
                    n: f.next().unwrap().into(),
                    width: f.next().unwrap().parse().unwrap(),
                    rows: Vec::new(),
                });
            }
            "R" => {
                assert!(inside);
                let rows = &mut cases.last_mut().unwrap().rows;
                let pos = f.next().unwrap().parse().unwrap();
                assert!(rows.last().is_none_or(|r| r.pos < pos));
                let side = f.next().unwrap().parse().unwrap();
                assert!(side < 2);
                let bit = match f.next().unwrap() {
                    "0" => false,
                    "1" => true,
                    _ => panic!("invalid CRT bit"),
                };
                let cols: Vec<usize> = f.map(|s| s.parse().unwrap()).collect();
                assert!(
                    cols.iter().all(|&c| (1..=MAX_COL).contains(&c))
                        && cols.windows(2).all(|w| w[0] < w[1])
                );
                rows.push(Row {
                    pos,
                    side,
                    bit,
                    cols,
                });
            }
            "E" => {
                assert!(inside);
                inside = false;
            }
            _ => panic!("bad frame"),
        }
    }
    assert!(!inside && !cases.is_empty());
    cases
}

fn keep_rows(rows: &[Row], peel: bool) -> Vec<bool> {
    let mut keep = vec![true; rows.len()];
    if !peel {
        return keep;
    }
    let mut counts = vec![0u32; MAX_COL + 1];
    let mut owners = vec![0usize; MAX_COL + 1];
    let mut active = Vec::new();
    for (i, row) in rows.iter().enumerate() {
        for &c in &row.cols {
            if counts[c] == 0 {
                active.push(c);
            }
            counts[c] += 1;
            owners[c] ^= i;
        }
    }
    active.retain(|&c| counts[c] == 1);
    while let Some(c) = active.pop() {
        if counts[c] != 1 {
            continue;
        }
        let i = owners[c];
        keep[i] = false;
        for &j in &rows[i].cols {
            counts[j] -= 1;
            owners[j] ^= i;
            if counts[j] == 1 {
                active.push(j);
            }
        }
    }
    keep
}

struct Layout {
    ids: Vec<usize>,
    slots: [Vec<usize>; 2],
    shared: usize,
    local: [usize; 2],
}
fn layout(rows: &[Row], split: bool, peel: bool) -> Layout {
    let keep = keep_rows(rows, peel);
    let by_slope = split && rows.iter().any(|r| r.side == 1);
    let mut seen = vec![0u8; MAX_COL + 1];
    let mut active = Vec::new();
    let mut slots = [Vec::new(), Vec::new()];
    for (i, row) in rows.iter().enumerate() {
        if !keep[i] {
            continue;
        }
        let side = if !split {
            0
        } else if by_slope {
            row.side
        } else {
            usize::from(i >= rows.len() / 2)
        };
        slots[side].push(i);
        for &c in &row.cols {
            if seen[c] == 0 {
                active.push(c);
            }
            seen[c] |= 1 << side;
        }
    }
    active.sort_unstable();
    let mut ids = vec![usize::MAX; MAX_COL + 1];
    let mut shared = 0;
    for &c in &active {
        if !split || seen[c] == 3 {
            ids[c] = shared;
            shared += 1;
        }
    }
    let mut local = [0, 0];
    if split {
        for c in active {
            if seen[c] == 3 {
                continue;
            }
            let side = usize::from(seen[c] == 2);
            ids[c] = shared + local[side];
            local[side] += 1;
        }
    }
    Layout {
        ids,
        slots,
        shared,
        local,
    }
}

#[derive(Clone)]
struct Bits {
    words: Vec<u64>,
    sign: bool,
}
impl Bits {
    fn new(row: &Row, ids: &[usize], cols: usize) -> Self {
        let mut words = vec![0; cols.div_ceil(64)];
        for &c in &row.cols {
            let col = ids[c];
            words[col / 64] |= 1 << (col % 64);
        }
        Self {
            words,
            sign: row.bit,
        }
    }
}
struct Basis {
    pivots: Vec<Option<Bits>>,
    floor: usize,
}
impl Basis {
    fn new(floor: usize, limit: usize) -> Self {
        Self {
            pivots: vec![None; limit - floor],
            floor,
        }
    }
    // The stored rows are triangular. On exit Some contains only columns below floor.
    fn reduce(&mut self, mut row: Bits) -> Option<Bits> {
        loop {
            while row.words.last() == Some(&0) {
                row.words.pop();
            }
            let Some(&word) = row.words.last() else {
                return Some(row);
            };
            let col = (row.words.len() - 1) * 64 + 63 - word.leading_zeros() as usize;
            if col < self.floor {
                return Some(row);
            }
            let old = &mut self.pivots[col - self.floor];
            if let Some(prior) = old {
                for (a, b) in row.words.iter_mut().zip(&prior.words) {
                    *a ^= b;
                }
                row.sign ^= prior.sign;
            } else {
                *old = Some(row);
                return None;
            }
        }
    }
}

type Emission = (usize, Bits);
fn local(rows: &[Row], plan: &Layout, side: usize) -> Vec<Emission> {
    let cols = plan.shared + plan.local[side];
    let mut basis = Basis::new(plan.shared, cols);
    let mut out = vec![];
    for &i in &plan.slots[side] {
        let r = &rows[i];
        if let Some(reduced) = basis.reduce(Bits::new(r, &plan.ids, cols)) {
            out.push((r.pos, reduced));
        }
    }
    out
}

#[derive(Debug, Default, PartialEq, Eq)]
struct Answer {
    coordinates: Vec<usize>,
    first: usize,
}
impl Answer {
    fn add(&mut self, pos: usize, sign: bool) {
        self.coordinates.push(pos);
        if self.first == 0 && sign {
            self.first = pos;
        }
    }
}
#[derive(Default)]
struct Sizes {
    live: [usize; 2],
    shared: usize,
    private: [usize; 2],
    sent: [usize; 2],
}
fn run(rows: &[Row], workers: usize, peel: bool) -> (Answer, Sizes) {
    let plan = layout(rows, workers != 0, peel);
    let mut answer = Answer::default();
    let mut basis = Basis::new(0, plan.shared);
    let mut sizes = Sizes {
        live: plan.slots.each_ref().map(Vec::len),
        shared: plan.shared,
        private: plan.local,
        ..Sizes::default()
    };
    if workers == 0 {
        for &i in &plan.slots[0] {
            let row = &rows[i];
            if let Some(dep) = basis.reduce(Bits::new(row, &plan.ids, plan.shared)) {
                answer.add(row.pos, dep.sign);
            }
        }
        return (answer, sizes);
    }
    let (a, b) = if workers == 2 {
        thread::scope(|s| {
            let right = s.spawn(|| local(rows, &plan, 1));
            (local(rows, &plan, 0), right.join().unwrap())
        })
    } else {
        (local(rows, &plan, 0), local(rows, &plan, 1))
    };
    sizes.sent = [a.len(), b.len()];
    let mut a = a.into_iter().peekable();
    let mut b = b.into_iter().peekable();
    loop {
        let next = match (a.peek(), b.peek()) {
            (Some(x), Some(y)) if x.0 < y.0 => a.next(),
            (Some(_), Some(_)) => b.next(),
            (Some(_), None) => a.next(),
            (None, Some(_)) => b.next(),
            (None, None) => break,
        };
        let (pos, bits) = next.unwrap();
        if let Some(dep) = basis.reduce(bits) {
            answer.add(pos, dep.sign);
        }
    }
    (answer, sizes)
}

fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let cases = read();
    let modes = [
        ("global", 0, false),
        ("local1", 1, false),
        ("local2", 2, false),
        ("global_peel", 0, true),
        ("local1_peel", 1, true),
        ("local2_peel", 2, true),
    ];
    if let [flag, method] = args.as_slice() {
        assert_eq!(flag, "--only");
        let &(_, workers, peel) = modes
            .iter()
            .find(|m| m.0 == method)
            .expect("unknown method");
        for case in &cases {
            let answer = run(&case.rows, workers, peel).0;
            println!("{} {} {}", case.n, answer.coordinates.len(), answer.first);
        }
        return;
    }
    assert!(args.len() <= 1);
    let reps = args
        .first()
        .map(|s| s.parse::<usize>().expect("rounds"))
        .unwrap_or(8);
    let answers: Vec<_> = cases.iter().map(|c| run(&c.rows, 0, false).0).collect();
    println!("round\tn_hex\tbits\tmethod\twall_ns\trows\tlive0\tlive1\tshared\tprivate0\tprivate1\temit0\temit1\tnullity\tfirst");
    for rep in 0..=reps {
        for (i, case) in cases.iter().enumerate() {
            for j in 0..modes.len() {
                let (name, workers, peel) = modes[(j + rep + i) % modes.len()];
                let start = Instant::now();
                let (answer, st) = black_box(run(black_box(&case.rows), workers, peel));
                let ns = start.elapsed().as_nanos();
                assert_eq!(answer, answers[i]);
                if rep > 0 {
                    println!(
                        "{rep}\t{}\t{}\t{name}\t{ns}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
                        case.n,
                        case.width,
                        case.rows.len(),
                        st.live[0],
                        st.live[1],
                        st.shared,
                        st.private[0],
                        st.private[1],
                        st.sent[0],
                        st.sent[1],
                        answer.coordinates.len(),
                        answer.first
                    );
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn all_prefixes_match_subset_oracle() {
        // Directly enumerate the GF(2) subset kernel. Include entirely empty rows,
        // shared-only rows, repeated singleton removal and interleaved private pivots.
        let mut seed = 33u32;
        for trial in 0..36 {
            let mut rows = vec![];
            let mut expected = Answer::default();
            let mut kernel = vec![(0u32, false)];
            let mut depth = 0;
            for pos in 1..=8 {
                seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
                let mask = (seed >> (trial % 8)) & 63;
                let bit = seed >> 30 == 1;
                let added: Vec<_> = kernel.iter().map(|&(c, s)| (c ^ mask, s ^ bit)).collect();
                kernel.extend(added);
                let count = kernel.iter().filter(|&&(c, _)| c == 0).count().ilog2();
                if count > depth {
                    let productive = kernel.iter().any(|&(c, s)| c == 0 && s);
                    expected.add(pos, productive);
                    depth = count;
                }
                rows.push(Row {
                    pos,
                    side: if trial % 2 == 0 { pos % 2 } else { 0 },
                    bit,
                    cols: (0..6)
                        .filter(|i| mask & (1 << i) != 0)
                        .map(|i| i + 1)
                        .collect(),
                });
            }
            for workers in 0..=2 {
                for peel in [false, true] {
                    assert_eq!(run(&rows, workers, peel).0, expected);
                }
            }
        }
    }
}
