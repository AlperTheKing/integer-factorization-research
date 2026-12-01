type MultiplierRows = Vec<(u64, f64)>;
struct TrainingLaws {
    // Odd/prime blocks each contain a pooled menu, then the four public bins.
    rows: Vec<MultiplierRows>,
}
impl TrainingLaws {
    fn global() -> &'static Self {
        static STATE: OnceLock<TrainingLaws> = OnceLock::new();
        STATE.get_or_init(|| {
            let mut rows = vec![Vec::new(); 10];
            for line in include_str!("../oracle/prime-training-menus.tsv")
                .lines()
                .skip(1)
            {
                let v: Vec<_> = line.split('\t').collect();
                assert_eq!(v[0], "40");
                let first = match v[1] {
                    "odd" => 0,
                    "prime" => 5,
                    _ => unreachable!(),
                };
                let step = if v[2] == "all" {
                    0
                } else {
                    1 + v[2].parse::<usize>().unwrap()
                };
                let entries: MultiplierRows = v[4]
                    .split(',')
                    .map(|s| {
                        let k = s.parse::<u64>().unwrap();
                        (k, (k as f64).sqrt())
                    })
                    .collect();
                assert_eq!(entries.len(), 512);
                assert!(rows[first + step].is_empty());
                rows[first + step] = entries;
            }
            assert!(rows.iter().all(|v| v.len() == 512));
            Self { rows }
        })
    }
    fn split(&self, n: u64, prime: bool, shape: bool) -> Option<u64> {
        let wheel = &tables().jumps;
        let index = usize::from(prime) * 5
            + if shape {
                1 + ((n >> 37) & 3) as usize
            } else {
                0
            };
        let scale = 2. * (n as f64).sqrt();
        for &(k, root) in &self.rows[index] {
            let original = 4 * u128::from(k) * u128::from(n);
            let first = ceil_root(original, scale * root);
            let s =
                first + u64::from(wheel[((k * (n & 63)) & 63) as usize][(first & 255) as usize]);
            if let Some(f) = discover(s, (u128::from(s) * u128::from(s) - original) as u64, n) {
                return Some(f);
            }
        }
        None
    }
}
const LAW_NAMES: [&str; 5] = [
    "oddPool",
    "oddShape",
    "primePool",
    "primeShape",
    "Hart2full",
];
fn law_solve(n: u64, a: usize) -> ([u64; 2], &'static str) {
    if a == 4 {
        return strong(n, 2);
    }
    assert_eq!(n.ilog2() + 1, 40);
    if let Some(f) = TrainingLaws::global().split(n, a >= 2, a % 2 != 0) {
        assert_eq!(n % f, 0);
        let q = n / f;
        return ([f.min(q), f.max(q)], "probe");
    }
    solve_extra(n, 4)
}
pub fn law_panel() {
    let mut state = 0x16d93fd85c0423ea;
    let mut input = String::from("bits\tn\n");
    let mut labels = String::from("bits\tn\tp\tq\tmin_bits\n");
    let mut seen = BTreeSet::new();
    while seen.len() < 1024 {
        let p = draw_prime(20, &mut state);
        let q = draw_prime(20, &mut state);
        let n = p * q;
        if p != q && n.ilog2() == 39 && seen.insert(n) {
            writeln!(input, "40\t{n}").unwrap();
            writeln!(labels, "40\t{n}\t{}\t{}\t20", p.min(q), p.max(q)).unwrap();
        }
    }
    fs::write("law_inputs.tsv", input).unwrap();
    fs::write("law_labels.tsv", labels).unwrap();
}
pub fn law_measure(path: &str) {
    let inputs: Vec<u64> = fs::read_to_string(path)
        .unwrap()
        .lines()
        .skip(1)
        .map(|l| l.split_once('\t').unwrap().1.parse().unwrap())
        .collect();
    for a in 0..5 {
        verify(653843512937, law_solve(653843512937, a).0);
    }
    let mut rows = Vec::new();
    for pass in 0..3 {
        for j in 0..inputs.len() {
            let ix = (j * 13 + pass * 17) % inputs.len();
            let n = inputs[ix];
            for slot in 0..5 {
                let arm = (ix + pass + slot) % 5;
                let t = Instant::now();
                let (pair, source) = black_box(law_solve(black_box(n), black_box(arm)));
                let ex = t.elapsed().as_nanos();
                verify(n, pair);
                let full = t.elapsed().as_nanos();
                rows.push((pass, slot, n, arm, pair, source, ex, full));
            }
        }
    }
    println!("pass\tslot\tbits\tn\tarm\tp\tq\tsource\textract_ns\tinclusive_ns");
    for (pass, slot, n, arm, [p, q], source, ex, full) in rows {
        println!(
            "{pass}\t{slot}\t40\t{n}\t{}\t{p}\t{q}\t{source}\t{ex}\t{full}",
            LAW_NAMES[arm]
        );
    }
}
