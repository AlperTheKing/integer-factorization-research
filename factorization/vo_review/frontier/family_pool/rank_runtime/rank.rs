use std::env;
use std::fs;
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use std::thread;
use std::time::Instant;

struct Matrix {
    family: Vec<usize>,
    outside: Vec<usize>,
    data: Vec<u64>,
    cols: usize,
    width: usize,
    exterior: usize,
    expected_rank: usize,
}

fn read_u32(input: &mut &[u8]) -> usize {
    let (a, b) = input.split_at(4);
    *input = b;
    u32::from_le_bytes(a.try_into().unwrap()) as usize
}

impl Matrix {
    fn read(path: &Path, split: bool) -> Matrix {
        let bytes = fs::read(path).unwrap();
        assert_eq!(&bytes[..8], b"RANKFIX1");
        let mut input = &bytes[8..];
        let base = read_u32(&mut input);
        let exterior = read_u32(&mut input);
        let n = read_u32(&mut input);
        let expected_rank = read_u32(&mut input);
        let cols = if split { base } else { base + exterior };
        let width = cols.div_ceil(64);
        let mut data = vec![0u64; n * width];
        let mut family = Vec::with_capacity(n);
        let mut outside = Vec::with_capacity(n);
        for row in data.chunks_mut(width) {
            family.push(read_u32(&mut input));
            let e = read_u32(&mut input);
            assert!(e <= exterior);
            outside.push(if split { e } else { 0 });
            let (packed, rest) = input.split_at(8 * base.div_ceil(64));
            input = rest;
            for (dst, word) in row.iter_mut().zip(packed.chunks_exact(8)) {
                *dst = u64::from_le_bytes(word.try_into().unwrap());
            }
            if !split && e > 0 {
                let col = base + e - 1;
                row[col / 64] |= 1 << (col % 64);
            }
        }
        assert!(input.is_empty());
        Matrix { family, outside, data, cols, width,
                 exterior: if split { exterior } else { 0 }, expected_rank }
    }
}

struct Basis {
    pivots: Vec<Box<[u64]>>,
    scratch: Vec<u64>,
}

impl Basis {
    // Reduce input (or input XOR other) by highest nonzero column.
    fn reduce(&mut self, row: &[u64], other: &[u64]) -> Option<usize> {
        self.scratch.clear();
        self.scratch.extend_from_slice(row);
        for (x, y) in self.scratch.iter_mut().zip(other) {
            *x ^= y;
        }
        loop {
            while self.scratch.last() == Some(&0) {
                self.scratch.pop();
            }
            let &last = self.scratch.last()?;
            let j = self.scratch.len() * 64 - 1 - last.leading_zeros() as usize;
            let pivot = &self.pivots[j];
            if pivot.is_empty() {
                return Some(j);
            }
            for (x, y) in self.scratch.iter_mut().zip(pivot) {
                *x ^= y;
            }
        }
    }

    fn insert(&mut self, row: &[u64], other: &[u64]) {
        if let Some(j) = self.reduce(row, other) {
            self.pivots[j] = self.scratch.clone().into_boxed_slice();
        }
    }
}

struct Span {
    base: Basis,
    first: Vec<Option<Box<[u64]>>>,
}

impl Span {
    fn local(m: &Matrix, worker: usize, workers: usize) -> Span {
        let mut s = Span {
            base: Basis { pivots: vec![Box::default(); m.cols], scratch: Vec::new() },
            first: vec![None; m.exterior],
        };
        for (i, row) in m.data.chunks_exact(m.width).enumerate() {
            if m.family[i] % workers == worker {
                s.add(m.outside[i], row);
            }
        }
        s
    }

    fn add(&mut self, e: usize, row: &[u64]) {
        if e == 0 {
            self.base.insert(row, &[]);
        } else if let Some(prior) = &self.first[e-1] {
            self.base.insert(row, prior);
        } else {
            self.first[e-1] = Some(row.into());
        }
    }

    fn merge(&mut self, other: Span) {
        for row in other.base.pivots.into_iter().filter(|r| !r.is_empty()) {
            self.base.insert(&row, &[]);
        }
        for (i, row) in other.first.into_iter().enumerate() {
            if let Some(r) = row {
                self.add(i+1, &r);
            }
        }
    }

    fn rank(&self) -> usize {
        self.base.pivots.iter().filter(|x| !x.is_empty()).count() +
            self.first.iter().filter(|x| x.is_some()).count()
    }

    fn check(&mut self, m: &Matrix) {
        assert_eq!(self.rank(), m.expected_rank);
        for (i, row) in m.data.chunks_exact(m.width).enumerate() {
            let e = m.outside[i];
            let prior = if e == 0 { &[][..] } else { self.first[e-1].as_deref().unwrap() };
            assert_eq!(self.base.reduce(row, prior), None);
        }
    }
}

fn span(m: &Matrix, workers: usize) -> Span {
    if workers == 1 {
        return Span::local(m, 0, 1);
    }
    thread::scope(|scope| {
        let handles: Vec<_> = (1..workers).map(|i|
            scope.spawn(move || Span::local(m, i, workers))).collect();
        let mut out = Span::local(m, 0, workers);
        for handle in handles {
            out.merge(handle.join().unwrap());
        }
        out
    })
}

const ARMS: [(bool,usize); 6] = [(false,1),(true,1),(false,2),(true,2),(false,4),(true,4)];

fn main() {
    let argv: Vec<_> = env::args().collect();
    let mut paths: Vec<PathBuf> = fs::read_dir(&argv[2]).unwrap().map(|r| r.unwrap().path())
        .filter(|p| p.extension().is_some_and(|e| e == "bin")).collect();
    paths.sort();
    assert_eq!(paths.len(), 16);
    if argv[1] == "rss" {
        let split = argv[3] == "split";
        let workers = argv[4].parse().unwrap();
        for path in paths {
            let m = Matrix::read(&path, split);
            assert_eq!(span(&m,workers).rank(), m.expected_rank);
        }
        return;
    }
    assert_eq!(argv[1], "time");
    let mut out = io::BufWriter::new(io::stdout().lock());
    writeln!(out,"trace\trep\tslot\tmethod\tworkers\tns\trows\trank\tinput_word_bytes").unwrap();
    for (case, path) in paths.iter().enumerate() {
        let mats = [Matrix::read(path,false), Matrix::read(path,true)];
        for (split,w) in ARMS {
            let m = &mats[split as usize];
            span(m,w).check(m);
        }
        for rep in 0..12 {
            for slot in 0..6 {
                let which = if rep < 6 {slot} else {5-slot};
                let (split,workers) = ARMS[(case + rep + which) % 6];
                let m = &mats[split as usize];
                let start = Instant::now();
                let result = span(std::hint::black_box(m),workers);
                let rank = std::hint::black_box(result.rank());
                drop(result);
                let ns = start.elapsed().as_nanos();
                assert_eq!(rank, m.expected_rank);
                writeln!(out,"{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
                         path.file_stem().unwrap().to_str().unwrap(),rep,slot,
                         if split {"split"} else {"unified"},workers,ns,m.family.len(),rank,
                         m.data.len()*8).unwrap();
            }
        }
    }
}
