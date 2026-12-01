#[allow(dead_code)]
mod study {
    include!("../../../octahedral/wide/bench.rs");
    include!("../../../cm_stage2/pilot/curve.rs");
    include!("../../bench/curves.rs");
    unsafe extern "C" {
        fn cm_polynomial_start();
        fn cm_derivative_values(values: *mut u64, labels: *const u64, count: isize, n: u64);
    }
    const SIZES: [usize; 3] = [48, 256, 1024];
    const METHODS: [&str; 7] = [
        "direct48",
        "deriv48",
        "direct256",
        "deriv256",
        "direct1024",
        "deriv1024",
        "edwards",
    ];
    type Stage = (Option<u64>, &'static str);

    // The coordinate table stores X^3 and Z^6 in Montgomery representation.
    fn table(m: Montgomery, idx: usize, size: usize) -> Result<Vec<(u64, u64)>, Stage> {
        let mut state = seed(m.n, idx);
        let mut q = loop {
            let (q, _, b) = sample::<true>(m, &mut state);
            match gcd(m.n, b) {
                1 => break q,
                d if d < m.n => return Err((Some(d), "discriminant")),
                _ => (),
            }
        };
        let mut ec = MarkedCurve::<true> {
            m,
            a: 0,
            exceptional: Signals::new(m),
        };
        for s in B1_POWERS {
            q = ec.times(q, s);
            if q.z == 0 {
                break;
            }
        }
        if let Some(d) = ec.exceptional.take(m) {
            return Err((Some(d), "stage1"));
        }
        if q.z == 0 {
            return Err((None, "infinity"));
        }
        let mut coords = Vec::with_capacity(size);
        let mut point = q;
        for i in 0..size {
            if i > 0 {
                point = ec.plus(point, q);
            }
            coords.push(ec.coordinate(point));
        }
        if let Some(d) = ec.exceptional.take(m) {
            return Err((Some(d), "table"));
        }
        Ok(coords)
    }

    fn inv_word(n: u64, unit: u64) -> u64 {
        let (mut r0, mut r1) = (n as i128, unit as i128);
        let (mut s0, mut s1) = (0i128, 1i128);
        while r1 != 0 {
            let q = r0 / r1;
            (r0, r1) = (r1, r0 - q * r1);
            (s0, s1) = (s1, s0 - q * s1);
        }
        assert_eq!(r0, 1);
        s0.rem_euclid(n as i128) as u64
    }

    fn affine(m: Montgomery, mut coords: Vec<(u64, u64)>) -> Result<Vec<u64>, u64> {
        coords.retain(|&(_, z)| z != 0);
        let mut prefixes = Vec::with_capacity(coords.len());
        let mut total = m.one;
        for &(_, z) in &coords {
            prefixes.push(total);
            total = m.mul(total, z);
        }
        let g = gcd(m.n, total);
        if g != 1 {
            if g < m.n {
                return Err(g);
            }
            return Err(coords
                .iter()
                .map(|&(_, z)| gcd(m.n, z))
                .find(|&d| d > 1 && d < m.n)
                .unwrap());
        }
        let mut inv = m.encode(inv_word(m.n, m.mul(total, 1)));
        // The prefix buffer is consumed backwards and reused for the affine labels.
        for (&(x, z), v) in coords.iter().rev().zip(prefixes.iter_mut().rev()) {
            *v = m.mul(m.mul(x, m.mul(inv, *v)), 1);
            inv = m.mul(inv, z);
        }
        prefixes.sort_unstable();
        prefixes.dedup();
        Ok(prefixes)
    }

    include!("blocked.rs");
    fn direct(m: Montgomery, xs: &[u64]) -> Option<u64> {
        if cfg!(cm_blocked) {
            return blocked_direct(m, xs);
        }
        let mut prod = m.one;
        for (i, &x) in xs.iter().enumerate() {
            for &y in &xs[..i] {
                prod = m.mul(prod, x - y);
            }
        }
        let g = gcd(m.n, prod);
        if g < m.n {
            return (g > 1).then_some(g);
        }
        for (i, &x) in xs.iter().enumerate() {
            for &y in &xs[..i] {
                let g = gcd(m.n, x - y);
                if g > 1 {
                    return Some(g);
                }
            }
        }
        unreachable!("distinct labels, saturated product")
    }
    fn values(n: u64, xs: &[u64]) -> Vec<u64> {
        let mut v = vec![0; xs.len()];
        unsafe {
            cm_derivative_values(v.as_mut_ptr(), xs.as_ptr(), xs.len() as isize, n);
        }
        v
    }
    fn derivative(m: Montgomery, xs: &[u64]) -> Option<u64> {
        if xs.len() < 2 {
            return None;
        }
        let ys = values(m.n, xs);
        let prod = ys.iter().fold(m.one, |acc, &v| m.mul(acc, v));
        let g = gcd(m.n, prod);
        if g < m.n {
            return (g > 1).then_some(g);
        }
        for (i, &v) in ys.iter().enumerate() {
            let g = gcd(m.n, v);
            if g == 1 {
                continue;
            }
            if g < m.n {
                return Some(g);
            }
            let x = xs[i];
            return Some(
                xs.iter()
                    .filter(|&&y| y != x)
                    .map(|&y| gcd(m.n, x.abs_diff(y)))
                    .find(|&h| h > 1 && h < m.n)
                    .unwrap(),
            );
        }
        unreachable!("saturated derivative product")
    }

    fn compare(m: Montgomery, xs: &[u64], polynomial: bool) -> Option<u64> {
        if polynomial {
            derivative(m, xs)
        } else {
            direct(m, xs)
        }
    }
    fn one(m: Montgomery, index: usize, k: usize, polynomial: bool) -> Stage {
        let coords = match table(m, index, k) {
            Ok(c) => c,
            Err(early) => return early,
        };
        let labels = match affine(m, coords) {
            Ok(c) => c,
            Err(d) => return (Some(d), "denominator"),
        };
        (compare(m, &labels, polynomial), "comparison")
    }
    fn service(n: u64, arm: usize) -> ([u64; 2], usize, &'static str) {
        if arm < 6 {
            let small = gcd(6, n);
            if small > 1 && small < n {
                return ([small.min(n / small), small.max(n / small)], 0, "small");
            }
            let m = Montgomery::new(n);
            for index in 0..4 {
                let (factor, stage) = one(m, index, SIZES[arm / 2], arm % 2 == 1);
                if let Some(d) = factor {
                    assert!(d > 1 && d < n && n % d == 0);
                    return ([d.min(n / d), d.max(n / d)], index + 1, stage);
                }
            }
        }
        let (pair, _, how) = extract(n, 3);
        (
            pair,
            if arm == 6 { 0 } else { 4 },
            if how == "direct" { "edwards" } else { "flint" },
        )
    }

    fn panel_product(input: &str, labels: &str) {
        let mut state = 0x89465b217fd3ac02;
        let mut seen = BTreeSet::new();
        let mut ns = String::from("bits\tn\n");
        let mut marked = String::from("bits\tn\tp\tq\n");
        for bits in [48, 56, 60] {
            let mut count = 0;
            while count < 10 {
                let a = draw_prime(bits / 2, &mut state);
                let b = draw_prime(bits / 2, &mut state);
                let n = a * b;
                if a != b && n.ilog2() + 1 == bits && seen.insert(n) {
                    count += 1;
                    writeln!(ns, "{bits}\t{n}").unwrap();
                    writeln!(marked, "{bits}\t{n}\t{}\t{}", a.min(b), a.max(b)).unwrap();
                }
            }
        }
        fs::write(input, ns).unwrap();
        fs::write(labels, marked).unwrap();
    }
    fn load_input(path: &str) -> Vec<(u32, u64)> {
        fs::read_to_string(path)
            .unwrap()
            .lines()
            .skip(1)
            .map(|line| {
                let (b, n) = line.split_once('\t').unwrap();
                (b.parse().unwrap(), n.parse().unwrap())
            })
            .collect()
    }

    fn full(inputs: &[(u32, u64)]) {
        for arm in 0..7 {
            verify(1009 * 1013, service(1009 * 1013, arm).0);
        }
        println!("pass\tslot\tbits\tn\tarm\tp\tq\tattempts\tstage\textract_ns\tcomplete_ns");
        let mut out = String::new();
        for pass in 0..3 {
            for j in 0..inputs.len() {
                let idx = (17 * j + 11 * pass) % inputs.len();
                let (bits, n) = inputs[idx];
                for slot in 0..7 {
                    let arm = (idx + 2 * pass + if pass % 2 == 0 { slot } else { 7 - slot }) % 7;
                    let start = Instant::now();
                    let ([p, q], tries, stage) = black_box(service(black_box(n), black_box(arm)));
                    let extraction = start.elapsed().as_nanos();
                    verify(n, [p, q]);
                    let total = start.elapsed().as_nanos();
                    writeln!(out,"{pass}\t{slot}\t{bits}\t{n}\t{}\t{p}\t{q}\t{tries}\t{stage}\t{extraction}\t{total}",METHODS[arm]).unwrap();
                }
            }
        }
        print!("{out}");
    }

    fn phase(inputs: &[(u32, u64)]) {
        let mut out = String::from(
            "pass\tbits\tn\tarm\tstage\td\tlabels\ttable_ns\taffine_ns\tcomparison_ns\n",
        );
        for pass in 0..3 {
            for (i, &(bits, n)) in inputs.iter().enumerate() {
                for slot in 0..6 {
                    let arm = (i + 2 * pass + if pass % 2 == 0 { slot } else { 6 - slot }) % 6;
                    let m = Montgomery::new(n);
                    let t = Instant::now();
                    let got = black_box(table(m, 0, SIZES[arm / 2]));
                    let table_ns = t.elapsed().as_nanos();
                    let mut aff_ns = 0;
                    let mut comp_ns = 0;
                    let mut l = 0;
                    let (d, stage) = match got {
                        Err(early) => early,
                        Ok(coords) => {
                            let start = Instant::now();
                            let aff = black_box(affine(m, coords));
                            aff_ns = start.elapsed().as_nanos();
                            match aff {
                                Err(d) => (Some(d), "denominator"),
                                Ok(xs) => {
                                    l = xs.len();
                                    let start = Instant::now();
                                    let d = black_box(compare(m, &xs, arm % 2 == 1));
                                    comp_ns = start.elapsed().as_nanos();
                                    (d, "comparison")
                                }
                            }
                        }
                    };
                    writeln!(out,"{pass}\t{bits}\t{n}\t{}\t{stage}\t{}\t{l}\t{table_ns}\t{aff_ns}\t{comp_ns}",METHODS[arm],d.unwrap_or(0)).unwrap();
                }
            }
        }
        print!("{out}");
    }
    include!("check.rs");

    pub(super) fn run(args: &[String]) {
        unsafe {
            cm_polynomial_start();
        }
        match args[1].as_str() {
            "panel" => panel_product(&args[2], &args[3]),
            "check" => check_product(),
            "bench" => full(&load_input(&args[2])),
            "phase" => phase(&load_input(&args[2])),
            "memory" => {
                let arm: usize = args[3].parse().unwrap();
                for (_, n) in load_input(&args[2]) {
                    verify(n, black_box(service(n, arm)).0);
                }
            }
            _ => panic!("expected panel, check, bench, phase or memory"),
        }
    }
}
fn main() {
    study::run(&std::env::args().collect::<Vec<_>>());
}
