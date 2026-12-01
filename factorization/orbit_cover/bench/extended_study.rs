const EXTRA_NAMES: [&str; 5] = ["cached315", "cached630", "parity630", "trained", "Edwards"];
struct More {
    one: crate::extension::Cached<315, 1>,
    two: crate::extension::Cached<630, 1>,
    parity: crate::extension::Cached<630, 2>,
    reference: Reference,
}
impl More {
    fn new() -> Self {
        Self {
            one: crate::extension::Cached::new(),
            two: crate::extension::Cached::new(),
            parity: crate::extension::Cached::new(),
            reference: Reference::new(),
        }
    }
    fn solve(&self, n: u64, arm: usize) -> ([u64; 2], Stats, bool) {
        let (f, s) = match arm {
            0 => self.one.solve(n, true),
            1 => self.two.solve(n, true),
            2 => self.parity.solve(n, true),
            3 => self.reference.split(n),
            _ => (None, Stats::default()),
        };
        if arm < 3 {
            assert!(f.is_some(), "{n} {}", EXTRA_NAMES[arm]);
        }
        let pair = if let Some(p) = f {
            [p.min(n / p), p.max(n / p)]
        } else {
            extract(n, 3).0
        };
        (pair, s, f.is_some())
    }
}
pub fn extra_setup() {
    for _ in 0..3 {
        let start = Instant::now();
        let a = black_box(crate::extension::Cached::<315, 1>::new());
        let a_ns = start.elapsed().as_nanos();
        let start = Instant::now();
        let b = black_box(crate::extension::Cached::<630, 1>::new());
        let b_ns = start.elapsed().as_nanos();
        let start = Instant::now();
        let c = black_box(crate::extension::Cached::<630, 2>::new());
        let c_ns = start.elapsed().as_nanos();
        println!(
            "{a_ns}\t{}\t{b_ns}\t{}\t{c_ns}\t{}",
            a.bytes(),
            b.bytes(),
            c.bytes()
        );
    }
}
pub fn extra_check() {
    let t = Tables::new();
    let more = More::new();
    let mut cases = 0;
    let mut state = 0x8c9325c0ab7d31f5u64;
    for bits in [20u32, 24, 28, 32, 36, 40] {
        let mut count = 0;
        while count < 160 {
            let p = draw_prime(bits / 2, &mut state);
            let q = draw_prime(bits / 2, &mut state);
            let n = p * q;
            if p == q || n.ilog2() + 1 != bits {
                continue;
            }
            count += 1;
            let (orig, stats) = t.solve(n, true, true);
            let (cached, st) = more.one.solve(n, true);
            assert_eq!(orig, cached);
            assert_eq!(stats.candidates, st.candidates);
            assert_eq!(stats.classes, st.classes);
            assert_eq!(stats.squares, st.squares);
            for (a, b) in [
                (more.two.solve(n, false), more.two.solve(n, true)),
                (more.parity.solve(n, false), more.parity.solve(n, true)),
            ] {
                assert!(a.0 == Some(p) || a.0 == Some(q));
                assert_eq!(a.0, b.0);
                assert_eq!(a.1.candidates, b.1.candidates);
                assert_eq!(a.1.classes, b.1.classes);
                assert!(a.1.squares >= b.1.squares);
            }
            cases += 1;
        }
    }
    println!(
        "verified {cases} equal cached paths and both even-modulus masks vs direct enumeration"
    );
}
pub fn extra_measure(path: &str) {
    let m = More::new();
    let inputs: Vec<u64> = fs::read_to_string(path)
        .unwrap()
        .lines()
        .skip(1)
        .map(|s| s.split_once('\t').unwrap().1.parse().unwrap())
        .collect();
    for a in 0..5 {
        verify(653843512937, m.solve(653843512937, a).0);
    }
    let mut out=String::from("pass\tslot\tbits\tn\tarm\tp\tq\tfront\tclasses\tcandidates\tsquares\textract_ns\tcomplete_ns\n");
    for pass in 0..4 {
        for j in 0..inputs.len() {
            let ix = (j * 17 + pass * 11) % inputs.len();
            let n = inputs[ix];
            for slot in 0..5 {
                let a = (ix + slot + pass) % 5;
                let start = Instant::now();
                let ([p, q], s, hit) = black_box(m.solve(black_box(n), black_box(a)));
                let ex = start.elapsed().as_nanos();
                verify(n, [p, q]);
                let total = start.elapsed().as_nanos();
                writeln!(
                    out,
                    "{pass}\t{slot}\t{}\t{n}\t{}\t{p}\t{q}\t{}\t{}\t{}\t{}\t{ex}\t{total}",
                    n.ilog2() + 1,
                    EXTRA_NAMES[a],
                    u8::from(hit),
                    s.classes,
                    s.candidates,
                    s.squares
                )
                .unwrap();
            }
        }
    }
    print!("{out}");
}
pub fn extra_worker() {
    use std::io::{self, BufRead, Write};
    let m = More::new();
    let mut out = io::stdout().lock();
    for row in io::stdin().lock().lines() {
        let row = row.unwrap();
        let mut cols = row.split_whitespace();
        let arm: usize = cols.next().unwrap().parse().unwrap();
        let (mut count, mut hash) = (0, 0u64);
        for word in cols {
            let n = word.parse().unwrap();
            let (pair, _, _) = black_box(m.solve(n, arm));
            verify(n, pair);
            count += 1;
            hash = hash.rotate_left(13) ^ pair[0] ^ pair[1].rotate_left(31);
        }
        writeln!(out, "{count} {hash}").unwrap();
        out.flush().unwrap();
    }
}
