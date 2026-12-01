#[allow(dead_code)]
#[path = "../bench/progression.rs"]
mod progression;
#[allow(dead_code)]
mod weighted;

#[allow(dead_code)]
mod study {
    include!("../../divisor_moments/octahedral/wide/bench.rs");
    use crate::progression::Stats;
    use crate::weighted::{Cached, Weighted};

    struct Trained {
        cells: [Vec<(u64, f64)>; 4],
        jumps: Vec<[u16; 256]>,
    }
    impl Trained {
        fn new() -> Self {
            let mut cells: [Vec<(u64, f64)>; 4] = std::array::from_fn(|_| vec![]);
            for line in include_str!("../../ratio_cover/oracle/prime-training-menus.tsv")
                .lines()
                .skip(1)
            {
                let f: Vec<_> = line.split('\t').collect();
                if f[1] != "prime" || f[2] == "all" {
                    continue;
                }
                cells[f[2].parse::<usize>().unwrap()] = f[4]
                    .split(',')
                    .map(|s| {
                        let k = s.parse::<u64>().unwrap();
                        (k, (k as f64).sqrt())
                    })
                    .collect();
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
            let mut stats = Stats::default();
            let scale = 2. * (n as f64).sqrt();
            for &(k, kr) in &self.cells[((n >> 37) & 3) as usize] {
                let d = 4 * u128::from(k) * u128::from(n);
                let mut s = (scale * kr) as u64;
                while u128::from(s) * u128::from(s) < d {
                    s += 1;
                }
                while s > 0 && u128::from(s - 1) * u128::from(s - 1) >= d {
                    s -= 1;
                }
                s += u64::from(self.jumps[((k * n) & 63) as usize][(s & 255) as usize]);
                let r = (u128::from(s) * u128::from(s) - d) as u64;
                let y = (r as f64).sqrt() as u64;
                stats.squares += 1;
                stats.candidates += 1;
                if y * y == r {
                    for v in [s - y, s + y] {
                        let p = gcd(v, n);
                        if p > 1 && p < n {
                            return (Some(p), stats);
                        }
                    }
                }
            }
            (None, stats)
        }
        fn bytes(&self) -> usize {
            std::mem::size_of::<Self>()
                + self.cells.iter().map(|c| c.capacity() * 16).sum::<usize>()
                + self.jumps.capacity() * 512
        }
    }
    const NAMES: [&str; 4] = ["width", "density", "trained", "Edwards"];
    struct Service {
        ordinary: Cached<630, 1>,
        weighted: Weighted,
        prior: Trained,
    }
    impl Service {
        fn new() -> Self {
            Self {
                ordinary: Cached::new(),
                weighted: Weighted::new(),
                prior: Trained::new(),
            }
        }
        fn solve(&self, n: u64, arm: usize) -> ([u64; 2], Stats, bool) {
            let (p, stats) = match arm {
                0 => self.ordinary.solve(n, true),
                1 => self.weighted.solve(n, true),
                2 => self.prior.split(n),
                _ => (None, Stats::default()),
            };
            if arm < 2 {
                assert!(p.is_some(), "missing guaranteed factor for {n}");
            }
            let pair = if let Some(p) = p {
                [p.min(n / p), p.max(n / p)]
            } else {
                extract(n, 3).0
            };
            (pair, stats, p.is_some())
        }
    }
    pub fn setup() {
        for _ in 0..3 {
            let start = Instant::now();
            let a = black_box(Cached::<630, 1>::new());
            let ta = start.elapsed().as_nanos();
            let start = Instant::now();
            let b = black_box(Weighted::new());
            let tb = start.elapsed().as_nanos();
            let start = Instant::now();
            let c = black_box(Trained::new());
            let tc = start.elapsed().as_nanos();
            println!(
                "{ta}\t{}\t{tb}\t{}\t{tc}\t{}",
                a.bytes(),
                b.bytes(),
                c.bytes()
            );
        }
    }
    pub fn generate(seed: u64, input: &str, labels: &str) {
        let mut state = seed;
        let mut seen = BTreeSet::new();
        let mut ns = String::from("bits\tn\n");
        let mut truth = String::from("bits\tn\tp\tq\n");
        while seen.len() < 256 {
            let p = draw_prime(20, &mut state);
            let q = draw_prime(20, &mut state);
            let n = p * q;
            if p == q || n.ilog2() != 39 || !seen.insert(n) {
                continue;
            }
            writeln!(ns, "40\t{n}").unwrap();
            writeln!(truth, "40\t{n}\t{}\t{}", p.min(q), p.max(q)).unwrap();
        }
        fs::write(input, ns).unwrap();
        fs::write(labels, truth).unwrap();
    }
    pub fn verify_filter() {
        let s = Weighted::new();
        let mut state = 0x8f34c274936e5a16u64;
        let mut count = 0;
        while count < 512 {
            let p = draw_prime(20, &mut state);
            let q = draw_prime(20, &mut state);
            let n = p * q;
            if p == q || n.ilog2() != 39 {
                continue;
            }
            let (a, x) = s.solve(n, true);
            let (b, y) = s.solve(n, false);
            assert!(a == Some(p) || a == Some(q));
            assert_eq!(a, b);
            assert_eq!(x.classes, y.classes);
            assert_eq!(x.candidates, y.candidates);
            assert!(x.squares <= y.squares);
            count += 1;
        }
        println!("{count} filtered paths checked against full candidate enumeration");
    }
    pub fn measure(path: &str) {
        let svc = Service::new();
        let inputs: Vec<u64> = fs::read_to_string(path)
            .unwrap()
            .lines()
            .skip(1)
            .map(|l| l.split_once('\t').unwrap().1.parse().unwrap())
            .collect();
        assert_eq!(inputs.len(), 256);
        for a in 0..4 {
            verify(653843512937, svc.solve(653843512937, a).0);
        }
        let mut out=String::from("pass\tslot\tn\tarm\tp\tq\tfront\tclasses\tcandidates\tsquares\textract_ns\tcomplete_ns\n");
        for pass in 0..4 {
            for j in 0..inputs.len() {
                let ix = (j * 17 + pass * 11) % inputs.len();
                let n = inputs[ix];
                for slot in 0..4 {
                    let arm = (ix + pass + slot) % 4;
                    let start = Instant::now();
                    let ([p, q], s, hit) = black_box(svc.solve(black_box(n), black_box(arm)));
                    let ex = start.elapsed().as_nanos();
                    verify(n, [p, q]);
                    let total = start.elapsed().as_nanos();
                    writeln!(
                        out,
                        "{pass}\t{slot}\t{n}\t{}\t{p}\t{q}\t{}\t{}\t{}\t{}\t{ex}\t{total}",
                        NAMES[arm],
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
        "check" => {
            weighted::audit_law();
            study::verify_filter();
        }
        "generate" => study::generate(
            u64::from_str_radix(&args[2], 16).unwrap(),
            &args[3],
            &args[4],
        ),
        "measure" => study::measure(&args[2]),
        _ => panic!("use setup, check, generate, measure"),
    }
}
