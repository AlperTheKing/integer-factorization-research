// Reuse the exact same ordinary parity basis and archive reader as rank.rs.
#[allow(dead_code)]
mod kernel {
    include!("rank.rs");
    use std::sync::mpsc::{channel, Sender};

    fn local_owned(m: &Matrix, worker: usize, workers: usize) -> Span {
        let mut out = Span {
            base: Basis { pivots: vec![Box::default(); m.cols], scratch: Vec::new() },
            first: vec![None; m.exterior],
        };
        for (i, row) in m.data.chunks_exact(m.width).enumerate() {
            let e = m.outside[i];
            let owner = if e == 0 { m.family[i] } else { e-1 };
            if owner % workers == worker {
                out.add(e, row);
            }
        }
        out
    }

    fn local(m: &Matrix, worker: usize, workers: usize, owner: bool) -> Span {
        if owner { local_owned(m,worker,workers) } else { Span::local(m,worker,workers) }
    }

    type Job = (usize, bool, Sender<Span>);

    fn fold(m: &Matrix, senders: &[Sender<Job>], workers: usize, owner: bool) -> Span {
        if workers == 1 {
            return Span::local(m,0,1);
        }
        let mut results = Vec::new();
        for tx in &senders[..workers-1] {
            let (done, result) = channel();
            tx.send((workers,owner,done)).unwrap();
            results.push(result);
        }
        let mut out = local(m,0,workers,owner);
        for rx in results {
            let other = rx.recv().unwrap();
            for row in other.base.pivots.into_iter().filter(|r| !r.is_empty()) {
                out.base.insert(&row, &[]);
            }
            for (i, r) in other.first.into_iter().enumerate() {
                if let Some(r) = r {
                    if let Some(prior) = &out.first[i] {
                        assert!(!owner);
                        out.base.insert(&r, prior);
                    } else {
                        out.first[i] = Some(r);
                    }
                }
            }
        }
        out
    }

    pub fn experiment() {
        let argv: Vec<_> = env::args().collect();
        let mut paths: Vec<_> = fs::read_dir(&argv[2]).unwrap().map(|r|r.unwrap().path())
            .filter(|p| p.extension().is_some_and(|e| e == "bin")).collect();
        paths.sort();
        assert_eq!(paths.len(),16);
        let arms = [(1,false),(2,false),(2,true),(4,false),(4,true)];
        let mut out = io::BufWriter::new(io::stdout().lock());
        let rss = argv[1] == "rss";
        let cap = if rss {argv[4].parse().unwrap()} else {4};
        if !rss { writeln!(out,"trace\trep\tslot\tmethod\tworkers\tns\trank").unwrap(); }
        for (case,path) in paths.iter().enumerate() {
            let m = Matrix::read(path,true);
            thread::scope(|scope| {
                let mut senders = Vec::new();
                for worker in 1..cap {
                    let (tx, rx) = channel::<Job>();
                    let matrix = &m;
                    scope.spawn(move || {
                        while let Ok((workers,owner,done)) = rx.recv() {
                            done.send(local(matrix,worker,workers,owner)).unwrap();
                        }
                    });
                    senders.push(tx);
                }
                if rss {
                    let owner = argv[3] == "owner";
                    assert_eq!(fold(&m,&senders,cap,owner).rank(),m.expected_rank);
                    return;
                }
                for (workers,owner) in arms {
                    fold(&m,&senders,workers,owner).check(&m);
                }
                for rep in 0..10 {
                    for slot in 0..5 {
                        let j = if rep<5 {slot} else {4-slot};
                        let (workers,owner) = arms[(case+rep+j)%5];
                        let start = Instant::now();
                        let s = fold(std::hint::black_box(&m),&senders,workers,owner);
                        let rank = std::hint::black_box(s.rank());
                        drop(s);
                        let elapsed = start.elapsed().as_nanos();
                        assert_eq!(rank,m.expected_rank);
                        writeln!(out,"{}\t{}\t{}\t{}\t{}\t{}\t{}",path.file_stem().unwrap().to_str().unwrap(),
                            rep,slot,if owner {"owner"} else {"family"},workers,elapsed,rank).unwrap();
                    }
                }
            });
        }
    }
}

fn main() {
    kernel::experiment();
}
