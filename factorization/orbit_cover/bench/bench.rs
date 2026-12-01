mod extension;
mod progression;

#[allow(dead_code)]
mod study {
    include!("../../divisor_moments/octahedral/wide/bench.rs");
    use crate::progression::{Stats, Tables};
    const METHODS: [&str; 7] = [
        "ordered",
        "paired",
        "ordered_masks",
        "paired_masks",
        "trained",
        "Edwards",
        "FLINT",
    ];

    struct Reference {
        cells: Vec<Vec<(u64, f64)>>,
        jumps: Vec<[u16; 256]>,
    }
    impl Reference {
        fn new() -> Self {
            let mut cells = vec![Vec::new(); 8];
            for (shape, src) in [
                (
                    true,
                    include_str!("../../ratio_cover/oracle/shape-menus.tsv"),
                ),
                (
                    false,
                    include_str!("../../ratio_cover/oracle/prime-training-menus.tsv"),
                ),
            ] {
                for line in src.lines().skip(1) {
                    let f: Vec<_> = line.split('\t').collect();
                    if (shape && (f[0] != "32" || f[1] != "shape"))
                        || (!shape && (f[0] != "40" || f[1] != "prime" || f[2] == "all"))
                    {
                        continue;
                    }
                    let idx = f[2].parse::<usize>().unwrap() + if shape { 0 } else { 4 };
                    cells[idx] = f[4]
                        .split(',')
                        .map(|k| {
                            let k = k.parse::<u64>().unwrap();
                            (k, (k as f64).sqrt())
                        })
                        .collect();
                }
            }
            assert!(cells.iter().all(|v| v.len() == 512));
            let mut sq = [false; 256];
            for z in 0..256 {
                sq[z * z % 256] = true;
            }
            let mut jumps = vec![[0u16; 256]; 64];
            for (k, row) in jumps.iter_mut().enumerate() {
                let mut next = 512;
                for s in (0..512).rev() {
                    if sq[(s * s + 256 - 4 * k) & 255] && (k % 2 == 1 || s % 2 == 1) {
                        next = s;
                    }
                    if s < 256 {
                        row[s] = (next - s) as u16;
                    }
                }
            }
            Self { cells, jumps }
        }
        fn split(&self, n: u64) -> (Option<u64>, Stats) {
            let width = n.ilog2() + 1;
            let bin = ((n >> (width - 3)) & 3) as usize + 4 * usize::from(width == 40);
            let scale = 2. * (n as f64).sqrt();
            let mut stats = Stats::default();
            for &(k, kr) in &self.cells[bin] {
                let target = 4 * (k as u128) * (n as u128);
                let mut s = (scale * kr) as u64;
                while u128::from(s) * u128::from(s) < target {
                    s += 1;
                }
                while s > 0 && u128::from(s - 1) * u128::from(s - 1) >= target {
                    s -= 1;
                }
                s += u64::from(self.jumps[((k * n) & 63) as usize][(s & 255) as usize]);
                let d = (u128::from(s) * u128::from(s) - target) as u64;
                let y = (d as f64).sqrt() as u64;
                stats.squares += 1;
                stats.candidates += 1;
                if y * y == d {
                    for v in [s - y, s + y] {
                        let f = gcd(v, n);
                        if f > 1 && f < n {
                            return (Some(f), stats);
                        }
                    }
                }
            }
            (None, stats)
        }
        fn bytes(&self) -> usize {
            std::mem::size_of::<Self>()
                + self.jumps.capacity() * 512
                + self.cells.capacity() * std::mem::size_of::<Vec<(u64, f64)>>()
                + self
                    .cells
                    .iter()
                    .map(|c| c.capacity() * std::mem::size_of::<(u64, f64)>())
                    .sum::<usize>()
        }
    }
    fn solve(n: u64, arm: usize, t: &Tables, r: &Reference) -> ([u64; 2], Stats, bool) {
        let (f, stats) = match arm {
            0..=3 => t.solve(n, arm % 2 == 1, arm >= 2),
            4 => r.split(n),
            _ => (None, Stats::default()),
        };
        if arm < 4 {
            assert!(
                f.is_some(),
                "failed complete front end: {n} {}",
                METHODS[arm]
            );
        }
        let pair = if let Some(p) = f {
            [p.min(n / p), p.max(n / p)]
        } else {
            extract(n, if arm == 6 { 2 } else { 3 }).0
        };
        (pair, stats, f.is_some())
    }
    include!("extended_study.rs");
    pub fn generate(seed: u64, input: &str, label: &str) {
        let mut state = seed;
        let mut ns = String::from("bits\tn\n");
        let mut labels = String::from("bits\tn\tp\tq\n");
        let mut seen = BTreeSet::new();
        for bits in [32, 40] {
            let mut count = 0;
            while count < 64 {
                let p = draw_prime(bits / 2, &mut state);
                let q = draw_prime(bits / 2, &mut state);
                let n = p * q;
                if p == q || n.ilog2() + 1 != bits || !seen.insert(n) {
                    continue;
                }
                count += 1;
                writeln!(ns, "{bits}\t{n}").unwrap();
                writeln!(labels, "{bits}\t{n}\t{}\t{}", p.min(q), p.max(q)).unwrap();
            }
        }
        fs::write(input, ns).unwrap();
        fs::write(label, labels).unwrap();
    }
    pub fn setup() {
        for _ in 0..3 {
            let start = Instant::now();
            let table = black_box(Tables::new());
            let elapsed = start.elapsed().as_nanos();
            let begin = Instant::now();
            let reference = black_box(Reference::new());
            let other = begin.elapsed().as_nanos();
            println!(
                "{elapsed}\t{}\t{other}\t{}",
                table.bytes(),
                reference.bytes()
            );
        }
    }
    pub fn check_progressions() {
        let t = Tables::new();
        let mut checks = 0;
        for width in [6u32, 8, 10, 12, 14, 16] {
            let bound = 1u64 << (width / 2);
            for p in bound / 2..bound {
                if !is_small_prime(p) {
                    continue;
                }
                for q in p + 1..bound {
                    if !is_small_prime(q) {
                        continue;
                    }
                    let n = p * q;
                    if n.ilog2() + 1 != width || gcd(n, 315) > 1 {
                        continue;
                    }
                    for paired in [false, true] {
                        let (d, raw) = t.solve(n, paired, false);
                        let (d2, filt) = t.solve(n, paired, true);
                        assert!(d == Some(p) || d == Some(q), "{n} {p} {q} {paired}");
                        assert_eq!(d, d2);
                        assert_eq!(raw.classes, filt.classes);
                        assert_eq!(raw.candidates, filt.candidates);
                        assert!(raw.squares >= filt.squares);
                        checks += 1;
                    }
                }
            }
        }
        println!("verified {checks} full filtered/unfiltered paired-path comparisons");
    }
    fn is_small_prime(n: u64) -> bool {
        n >= 2 && (2..=n.isqrt()).all(|d| n % d != 0)
    }
    pub fn measure(input: &str) {
        let t = Tables::new();
        let refm = Reference::new();
        let ns: Vec<u64> = fs::read_to_string(input)
            .unwrap()
            .lines()
            .skip(1)
            .map(|s| s.split_once('\t').unwrap().1.parse().unwrap())
            .collect();
        assert_eq!(ns.len(), 128);
        for arm in 0..7 {
            verify(653843512937, solve(653843512937, arm, &t, &refm).0);
        }
        let mut out=String::from("pass\tslot\tbits\tn\tarm\tp\tq\tfront\tclasses\tcandidates\tsquares\textract_ns\tcomplete_ns\n");
        for pass in 0..4 {
            for j in 0..ns.len() {
                let ix = (j * 17 + pass * 11) % ns.len();
                let n = ns[ix];
                for slot in 0..7 {
                    let arm = (ix + pass + slot) % 7;
                    let start = Instant::now();
                    let ([p, q], s, hit) =
                        black_box(solve(black_box(n), black_box(arm), &t, &refm));
                    let ex = start.elapsed().as_nanos();
                    verify(n, [p, q]);
                    let total = start.elapsed().as_nanos();
                    writeln!(
                        out,
                        "{pass}\t{slot}\t{}\t{n}\t{}\t{p}\t{q}\t{}\t{}\t{}\t{}\t{ex}\t{total}",
                        n.ilog2() + 1,
                        METHODS[arm],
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
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    match args[1].as_str() {
        "setup" => study::setup(),
        "extra_setup" => study::extra_setup(),
        "worker" => study::extra_worker(),
        "extra_check" => study::extra_check(),
        "extra_measure" => study::extra_measure(&args[2]),
        "check" => study::check_progressions(),
        "generate" => study::generate(
            u64::from_str_radix(&args[2], 16).unwrap(),
            &args[3],
            &args[4],
        ),
        "measure" => study::measure(&args[2]),
        _ => panic!("use setup, check, generate or measure"),
    }
}
