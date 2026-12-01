#[allow(dead_code)]
mod study {
    include!("../../../octahedral/wide/bench.rs");
    include!("../../../cm_stage2/pilot/curve.rs");
    include!("../../bench/curves.rs");

    const NAMES: [&str; 6] = [
        "full24", "sparse24", "full48", "sparse48", "wheel", "edwards",
    ];
    const fn is_prime(v: usize) -> bool {
        if v < 2 {
            return false;
        }
        let mut d = 2;
        while d * d <= v {
            if v % d == 0 {
                return false;
            }
            d += 1;
        }
        true
    }
    const fn masks<const K: usize>(sparse: bool) -> [u64; K] {
        let mut result = [0u64; K];
        let mut a = 2;
        while a <= K {
            let mut b = 1;
            while b < a {
                let h = a * a + a * b + b * b;
                if !sparse || (h > 47 && is_prime(h)) {
                    result[a - 1] |= 1 << (b - 1);
                }
                b += 1;
            }
            a += 1;
        }
        result
    }
    const FULL24: [u64; 24] = masks(false);
    const SPARSE24: [u64; 24] = masks(true);
    const FULL48: [u64; 48] = masks(false);
    const SPARSE48: [u64; 48] = masks(true);

    fn sweep<const K: usize>(
        m: Montgomery,
        coords: &[(u64, u64); K],
        mask: &[u64; K],
        recover: bool,
    ) -> Option<u64> {
        let mut product = m.one;
        for (a, &row) in mask.iter().enumerate() {
            let (x, z) = coords[a];
            let mut bits = row;
            while bits != 0 {
                let b = bits.trailing_zeros() as usize;
                bits &= bits - 1;
                let (v, w) = coords[b];
                let d = m.sub(m.mul(x, w), m.mul(v, z));
                if d == 0 {
                    continue;
                }
                if recover {
                    let g = gcd(m.n, d);
                    if g > 1 {
                        return Some(g);
                    }
                } else {
                    product = m.mul(product, d);
                }
            }
        }
        if recover {
            return None;
        }
        match gcd(m.n, product) {
            1 => None,
            g if g == m.n => sweep(m, coords, mask, true),
            g => Some(g),
        }
    }

    fn search<const K: usize>(
        ec: &mut MarkedCurve<true>,
        mut q: Jacob,
        mask: &[u64; K],
    ) -> (Option<u64>, &'static str) {
        for e in B1_POWERS {
            q = ec.times(q, e);
            if q.z == 0 {
                break;
            }
        }
        if let Some(d) = ec.exceptional.take(ec.m) {
            return (Some(d), "stage1");
        }
        if q.z == 0 {
            return (None, "infinity");
        }
        let mut current = q;
        let mut coords = [(0, 0); K];
        for (k, coord) in coords.iter_mut().enumerate() {
            if k > 0 {
                current = ec.plus(current, q);
            }
            *coord = ec.coordinate(current);
        }
        if let Some(d) = ec.exceptional.take(ec.m) {
            return (Some(d), "table");
        }
        (sweep(ec.m, &coords, mask, false), "comparison")
    }

    fn single<const K: usize>(
        ec: &mut MarkedCurve<true>,
        idx: usize,
        mask: &[u64; K],
    ) -> (Option<u64>, &'static str) {
        let mut state = seed(ec.m.n, idx);
        loop {
            let (q, _, b) = sample::<true>(ec.m, &mut state);
            let d = gcd(ec.m.n, b);
            if d == ec.m.n {
                continue;
            }
            if d > 1 {
                return (Some(d), "discriminant");
            }
            return search(ec, q, mask);
        }
    }
    fn prefix<const K: usize>(n: u64, mask: &[u64; K]) -> (Option<u64>, usize, &'static str) {
        let small = gcd(n, 6);
        if small > 1 {
            return ((small < n).then_some(small), 0, "small");
        }
        let m = Montgomery::new(n);
        let mut ec = MarkedCurve::<true> {
            m,
            a: 0,
            exceptional: Signals::new(m),
        };
        for idx in 0..4 {
            let (d, stage) = single(&mut ec, idx, mask);
            if d.is_some() {
                return (d, idx + 1, stage);
            }
        }
        (None, 4, "miss")
    }

    fn solve(n: u64, arm: usize) -> ([u64; 2], &'static str, usize, &'static str) {
        let (d, attempts, stage) = match arm {
            0 => prefix(n, &FULL24),
            1 => prefix(n, &SPARSE24),
            2 => prefix(n, &FULL48),
            3 => prefix(n, &SPARSE48),
            4 => screen::<true>(n, 4),
            5 => (None, 0, "baseline"),
            _ => unreachable!(),
        };
        if let Some(d) = d {
            assert!(d > 1 && d < n && n % d == 0);
            let q = n / d;
            ([d.min(q), d.max(q)], "family", attempts, stage)
        } else {
            let (pair, _, source) = extract(n, 3);
            (
                pair,
                if source == "direct" {
                    "edwards"
                } else {
                    "flint"
                },
                attempts,
                stage,
            )
        }
    }

    fn cases(path: &str) -> Vec<(u32, u64)> {
        let txt = fs::read_to_string(path).unwrap();
        let result: Vec<(u32, u64)> = txt
            .lines()
            .skip(1)
            .map(|row| {
                let (bits, n) = row.split_once('\t').unwrap();
                (bits.parse().unwrap(), n.parse().unwrap())
            })
            .collect();
        assert_eq!(result.len(), 144);
        for &(bits, n) in &result {
            assert_eq!(bits, n.ilog2() + 1);
        }
        result
    }

    fn new_panel(input: &str, labels: &str) {
        let mut state = 0x8b67d5a329e1c40f;
        let mut seen = BTreeSet::new();
        let mut ns = String::from("bits\tn\n");
        let mut lab = String::from("bits\tn\tp\tq\n");
        for bits in [48, 56, 60] {
            let mut k = 0;
            while k < 48 {
                let a = draw_prime(bits / 2, &mut state);
                let b = draw_prime(bits / 2, &mut state);
                let n = a * b;
                if a != b && n.ilog2() + 1 == bits && seen.insert(n) {
                    k += 1;
                    writeln!(ns, "{bits}\t{n}").unwrap();
                    writeln!(lab, "{bits}\t{n}\t{}\t{}", a.min(b), a.max(b)).unwrap();
                }
            }
        }
        fs::write(input, ns).unwrap();
        fs::write(labels, lab).unwrap();
    }

    fn check_masks<const K: usize>(sparse: bool, reference: &[u64; K]) {
        let mut nanos = 0;
        for _ in 0..256 {
            let start = Instant::now();
            let built = black_box(masks::<K>(black_box(sparse)));
            nanos += start.elapsed().as_nanos();
            assert_eq!(built, *reference);
        }
        for a in 1..=K {
            for b in 1..a {
                let h = (a * a + a * b + b * b) as u64;
                assert_eq!(
                    (reference[a - 1] >> (b - 1)) & 1 != 0,
                    !sparse || (h > 47 && prime(h))
                );
            }
        }
        let count: u32 = reference.iter().map(|x| x.count_ones()).sum();
        println!(
            "K={K} sparse={sparse} mask_bytes={} pairs={count} mean_build_ns={:.1}",
            size_of_val(reference),
            nanos as f64 / 256.0
        );
    }
    fn audit_panel(path: &str) {
        println!("bits\tn\tcurve\tfull24\tsparse24\tfull48\tsparse48");
        for (bits, n) in cases(path) {
            let m = Montgomery::new(n);
            let mut ec = MarkedCurve::<true> {
                m,
                a: 0,
                exceptional: Signals::new(m),
            };
            for k in 0..4 {
                let values = [
                    single(&mut ec, k, &FULL24),
                    single(&mut ec, k, &SPARSE24),
                    single(&mut ec, k, &FULL48),
                    single(&mut ec, k, &SPARSE48),
                ];
                let printed = values.map(|(v, s)| match v {
                    Some(d) => format!("{s}/{d}"),
                    None => String::from("-"),
                });
                println!("{bits}\t{n}\t{}\t{}", k + 1, printed.join("\t"));
            }
        }
    }
    pub(super) fn run(args: &[String]) {
        match args[1].as_str() {
            "panel" => {
                new_panel(&args[2], &args[3]);
                return;
            }
            "masks" => {
                check_masks(false, &FULL24);
                check_masks(true, &SPARSE24);
                check_masks(false, &FULL48);
                check_masks(true, &SPARSE48);
                return;
            }
            "audit" => {
                audit_panel(&args[2]);
                return;
            }
            "bench" => (),
            _ => panic!("expected panel, masks, audit or bench"),
        }
        let inputs = cases(&args[2]);
        for arm in 0..6 {
            verify(1009 * 1013, solve(black_box(1009 * 1013), arm).0);
        }
        let mut rows = Vec::with_capacity(4 * 6 * 144);
        for pass in 0..4 {
            for k in 0..inputs.len() {
                let idx = (37 * k + 11 * pass) % inputs.len();
                let (bits, n) = inputs[idx];
                for slot in 0..6 {
                    let s = if pass % 2 == 0 { slot } else { 6 - slot };
                    let arm = (idx + 2 * pass + s) % 6;
                    let start = Instant::now();
                    let (pair, source, attempts, stage) =
                        black_box(solve(black_box(n), black_box(arm)));
                    let e = start.elapsed().as_nanos();
                    verify(black_box(n), black_box(pair));
                    let t = start.elapsed().as_nanos();
                    rows.push((
                        pass, slot, bits, n, arm, pair, source, attempts, stage, e, t,
                    ));
                }
            }
        }
        println!(
            "pass\tslot\tbits\tn\tarm\tp\tq\tsource\tattempts\tstage\textract_ns\tcomplete_ns"
        );
        for (pass, slot, bits, n, arm, [p, q], source, attempts, stage, e, t) in rows {
            println!("{pass}\t{slot}\t{bits}\t{n}\t{}\t{p}\t{q}\t{source}\t{attempts}\t{stage}\t{e}\t{t}",NAMES[arm]);
        }
    }
}
fn main() {
    study::run(&std::env::args().collect::<Vec<_>>());
}
