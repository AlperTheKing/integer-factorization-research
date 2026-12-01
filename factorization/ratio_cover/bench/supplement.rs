#[allow(dead_code)]
mod kernel;
#[allow(dead_code)]
mod study {
    include!("../../divisor_moments/octahedral/wide/bench.rs");
    use super::kernel::Tables;
    use std::sync::OnceLock;

    const METHODS: [&str; 11] = [
        "cover512",
        "model128",
        "model512",
        "Hart480",
        "Edwards",
        "FLINT",
        "Fermat256",
        "stride315",
        "SmithLehman",
        "FLINT_SQUFOF",
        "FLINT_OLF",
    ];
    unsafe extern "C" {
        fn MakeIssq();
        fn MakePrimeTable();
        fn LehmanFactor(n: u64, tune: f64, olf: f64, trial: u32, cut: f64) -> u64;
        fn n_factor_SQUFOF(n: u64, iters: u64) -> u64;
        fn n_factor_one_line(n: u64, iters: u64) -> u64;
    }
    struct Extras {
        orders: Vec<(u32, Vec<(u64, f64)>)>,
        jumps: Vec<Vec<u16>>,
        fermat: Vec<Vec<u16>>,
    }
    fn jump_tables(moduli: usize, scaled: bool) -> Vec<Vec<u16>> {
        let mut squares = [false; 256];
        for i in 0..256 {
            squares[i * i & 255] = true;
        }
        (0..moduli)
            .map(|m| {
                let mut row = vec![0; 256];
                let d = if scaled { 4 * m } else { 2 * m + 1 };
                let mut next = 512;
                for s in (0..512).rev() {
                    if squares[(s * s + 256 - d) & 255] && (!scaled || m % 2 == 1 || s % 2 == 1) {
                        next = s;
                    }
                    if s < 256 {
                        row[s] = (next - s) as u16;
                    }
                }
                row
            })
            .collect()
    }
    fn tables() -> &'static Extras {
        static STATE: OnceLock<Extras> = OnceLock::new();
        STATE.get_or_init(|| {
            let orders = include_str!("../oracle/menus.tsv")
                .lines()
                .skip(1)
                .map(|line| {
                    let (w, ks) = line.split_once('\t').unwrap();
                    let vals = ks
                        .split(',')
                        .map(|v| {
                            let k: u64 = v.parse().unwrap();
                            (k, (k as f64).sqrt())
                        })
                        .collect::<Vec<_>>();
                    assert_eq!(vals.len(), 512);
                    (w.parse().unwrap(), vals)
                })
                .collect();
            Extras {
                orders,
                jumps: jump_tables(64, true),
                fermat: jump_tables(128, false),
            }
        })
    }
    fn ceil_root(x: u128, hint: f64) -> u64 {
        let mut s = hint as u64;
        while (s as u128) * (s as u128) < x {
            s += 1
        }
        while s > 0 && ((s - 1) as u128) * ((s - 1) as u128) >= x {
            s -= 1
        }
        s
    }
    fn discover(s: u64, z: u64, n: u64) -> Option<u64> {
        let y = (z as f64).sqrt() as u64;
        if y * y != z {
            return None;
        }
        [s - y, s + y]
            .into_iter()
            .map(|a| gcd(a, n))
            .find(|&d| d > 1 && d < n)
    }
    fn model(n: u64, limit: usize) -> Option<u64> {
        let t = tables();
        let scale = 2. * (n as f64).sqrt();
        for &(k, root) in &t
            .orders
            .iter()
            .find(|(w, _)| *w == n.ilog2() + 1)
            .unwrap()
            .1[..limit]
        {
            let x = 4 * k as u128 * n as u128;
            let mut s = ceil_root(x, scale * root);
            s += u64::from(t.jumps[((k * (n & 63)) & 63) as usize][(s & 255) as usize]);
            if let Some(d) = discover(s, (s as u128 * s as u128 - x) as u64, n) {
                return Some(d);
            }
        }
        None
    }
    fn fermat(n: u64) -> Option<u64> {
        let steps = &tables().fermat[((n & 255) / 2) as usize];
        let mut a = ceil_root(n as u128, (n as f64).sqrt());
        a += u64::from(steps[(a & 255) as usize]);
        let mut v = a * a - n;
        for _ in 0..512 {
            if let Some(d) = discover(a, v, n) {
                return Some(d);
            }
            let g = 1 + u64::from(steps[((a + 1) & 255) as usize]);
            v += g * (2 * a + g);
            a += g;
        }
        None
    }
    fn solve_extra(n: u64, arm: usize) -> ([u64; 2], &'static str) {
        let d = match arm {
            0 => Tables::global().search(n, 1).0,
            1 => model(n, 128),
            2 => model(n, 512),
            3 => Tables::global().search(n, 5).0,
            4 => None,
            5 => return (flint(n), "FLINT"),
            6 => fermat(n),
            7 => Tables::global().search(n, 6).0,
            8 => {
                assert!(n.ilog2() < 43);
                Some(unsafe {
                    LehmanFactor(n, if n.ilog2() == 39 { 6.0 } else { 2.75 }, 0., 0, 0.1)
                })
            }
            9 => Some(unsafe { n_factor_SQUFOF(n, 50000) }),
            10 => Some(unsafe { n_factor_one_line(n, 512) }),
            _ => unreachable!(),
        };
        if let Some(p) = d.filter(|&p| p > 1 && p < n) {
            assert_eq!(n % p, 0);
            let q = n / p;
            return ([p.min(q), p.max(q)], "probe");
        }
        let (f, _, kind) = extract(n, 3);
        (f, if kind == "direct" { "Edwards" } else { "FLINT" })
    }
    #[cfg(specialist)]
    include!("specialist.rs");
    pub fn fresh_small() {
        let mut state = 0xa5ea41d8c703f966u64;
        let mut inputs = String::from("bits\tn\n");
        let mut expected = String::from("bits\tn\tp\tq\tmin_bits\n");
        let mut seen = BTreeSet::new();
        for (x, y) in [(16, 16), (20, 20), (12, 28), (15, 25), (18, 22), (19, 21)] {
            let mut size = 0;
            while size < 128 {
                let a = draw_prime(x, &mut state);
                let b = draw_prime(y, &mut state);
                let n = a * b;
                if a != b && n.ilog2() + 1 == x + y && seen.insert(n) {
                    writeln!(inputs, "{}\t{n}", x + y).unwrap();
                    writeln!(expected, "{}\t{n}\t{}\t{}\t{x}", x + y, a.min(b), a.max(b)).unwrap();
                    size += 1;
                }
            }
        }
        fs::write("fresh_inputs.tsv", inputs).unwrap();
        fs::write("fresh_labels.tsv", expected).unwrap();
    }
    pub fn measure(path: &str, small: bool) {
        let inputs = fs::read_to_string(path)
            .unwrap()
            .lines()
            .skip(1)
            .map(|l| l.split_once('\t').unwrap().1.parse::<u64>().unwrap())
            .collect::<Vec<_>>();
        let total = if small { 11 } else { 6 };
        unsafe {
            MakeIssq();
            MakePrimeTable();
        }
        for arm in 0..total {
            verify(65521 * 65519, solve_extra(65521 * 65519, arm).0);
        }
        let mut rows = Vec::new();
        for pass in 0..3 {
            for j in 0..inputs.len() {
                let ix = (j * 13 + pass * 17) % inputs.len();
                let n = inputs[ix];
                for slot in 0..total {
                    let arm = (ix + pass + slot) % total;
                    let start = Instant::now();
                    let (pairs, source) = black_box(solve_extra(black_box(n), black_box(arm)));
                    let ex = start.elapsed().as_nanos();
                    verify(n, pairs);
                    let full = start.elapsed().as_nanos();
                    rows.push((pass, slot, n, arm, pairs, source, ex, full));
                }
            }
        }
        println!("pass\tslot\tbits\tn\tarm\tp\tq\tsource\textract_ns\tinclusive_ns");
        for (pass, slot, n, arm, [p, q], src, ex, full) in rows {
            println!(
                "{pass}\t{slot}\t{}\t{n}\t{}\t{p}\t{q}\t{src}\t{ex}\t{full}",
                n.ilog2() + 1,
                METHODS[arm]
            );
        }
    }
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    match args[1].as_str() {
        #[cfg(training_law)]
        "lawnew" => study::law_panel(),
        #[cfg(training_law)]
        "law" => study::law_measure(&args[2]),
        #[cfg(specialist)]
        "specialist" => study::strong_bench(&args[2]),
        #[cfg(specialist)]
        "new" => study::strong_panel(),
        #[cfg(specialist)]
        "setup" => study::strong_setup(),
        #[cfg(specialist)]
        "worker" => study::strong_worker(),
        "panel" => study::fresh_small(),
        "wide" | "small" => study::measure(&args[2], args[1] == "small"),
        _ => panic!("panel, wide FILE, or small FILE"),
    }
}
