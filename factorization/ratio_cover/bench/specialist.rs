#[cfg(training_law)]
include!("training_law.rs");
#[cfg(location)]
include!("location.rs");
#[cfg(location)]
const SPECIAL_NAMES: [&str; 9] = [
    "cover512",
    "model512",
    "Hart2full",
    "Hart2_512",
    "Edwards",
    "Fermat256",
    "Hart2trial",
    "shape512",
    "shapeFiltered",
];
#[cfg(not(location))]
const SPECIAL_NAMES: [&str; 7] = [
    "cover512",
    "model512",
    "Hart2full",
    "Hart2_512",
    "Edwards",
    "Fermat256",
    "Hart2trial",
];

struct HartTables {
    roots: Vec<[f64; 2]>,
    shift: [[u8; 32]; 32],
    trial: Vec<(u64, u64)>,
}

impl HartTables {
    fn global() -> &'static Self {
        static HART: OnceLock<HartTables> = OnceLock::new();
        HART.get_or_init(|| {
            let roots = (0..1u64 << 21)
                .map(|i| {
                    [
                        ((3465 * i) as f64).sqrt(),
                        if i % 11 == 0 {
                            0.
                        } else {
                            ((315 * i) as f64).sqrt()
                        },
                    ]
                })
                .collect();
            let mut shift = [[0; 32]; 32];
            for (kn, row) in shift.iter_mut().enumerate() {
                let c = kn + 1;
                let m = if kn % 2 == 0 {
                    2
                } else if c % 4 == 0 {
                    8
                } else if c % 8 == 2 {
                    16
                } else {
                    32
                };
                for (floor, step) in row.iter_mut().enumerate() {
                    *step = (0..32)
                        .find(|&d| {
                            let s = (floor + d) % m;
                            if m == 2 {
                                s == 1
                            } else {
                                s == c % m || (m > 8 && (s + c) % m == 0)
                            }
                        })
                        .unwrap() as u8;
                }
            }
            let trial = (3..=10321u64)
                .step_by(2)
                .filter(|p| (3..=p.isqrt()).step_by(2).all(|d| p % d != 0))
                .map(|p| (p, u64::MAX / p + 1))
                .collect();
            Self {
                roots,
                shift,
                trial,
            }
        })
    }

    fn factor(&self, n: u64, limit: usize, trial: bool) -> Option<u64> {
        if trial {
            let bound = (n as f64).cbrt().round() as u64;
            for &(p, inverse) in &self.trial {
                if p > bound {
                    break;
                }
                let quotient = ((inverse as u128 * n as u128) >> 64) as u64;
                if quotient * p == n {
                    return Some(p);
                }
            }
        }
        let sqrt_n = (n as f64).sqrt();
        let f = sqrt_n as u64;
        if f * f == n {
            return Some(f);
        }
        let scaled = 2. * sqrt_n;
        let mut remaining = limit;
        for (i, row) in self.roots.iter().enumerate().skip(1) {
            for (mult, &root) in [3465, 315].into_iter().zip(row) {
                if root == 0. {
                    continue;
                }
                let k = i as u64 * mult;
                let lower = (scaled * root + 0.9999999665) as u64;
                let s = lower
                    + self.shift[((k * (n & 31)) & 31) as usize][(lower & 31) as usize] as u64;
                // At w<=40 bits, any positive true difference at this first position
                // fits well below 2^63 even when the two individual products exceed u64.
                let delta = s.wrapping_mul(s).wrapping_sub(k.wrapping_mul(4 * n)) as i64;
                let y = (delta as f64).sqrt() as u64;
                if delta >= 0 && y * y == delta as u64 {
                    let d = gcd(s + y, n);
                    if 1 < d && d < n {
                        return Some(d);
                    }
                }
                remaining -= 1;
                if remaining == 0 {
                    return None;
                }
            }
        }
        None
    }
}
fn strong(n: u64, arm: usize) -> ([u64; 2], &'static str) {
    assert!((32..=40).contains(&(n.ilog2() + 1)) && n % 2 == 1);
    let (limit, trial) = match arm {
        #[cfg(location)]
        7 | 8 => return shape_solve(n, arm == 8),
        0 => return solve_extra(n, 0),
        1 => return solve_extra(n, 2),
        2 => (usize::MAX, false),
        3 => (512, false),
        4 => return solve_extra(n, 4),
        5 => return solve_extra(n, 6),
        6 => (usize::MAX, true),
        _ => unreachable!(),
    };
    match HartTables::global().factor(n, limit, trial) {
        Some(f) => {
            assert_eq!(n % f, 0);
            let q = n / f;
            ([f.min(q), f.max(q)], "probe")
        }
        None => solve_extra(n, 4),
    }
}
pub fn strong_panel() {
    #[cfg(not(location))]
    let (tag, mut state) = ("specialist", 0x71649dcb883a0e5f);
    #[cfg(location)]
    let (tag, mut state) = ("location", 0x73c015a6da79cf4e);
    let mut inputs = String::from("bits\tn\n");
    let mut expected = String::from("bits\tn\tp\tq\tmin_bits\n");
    let mut seen = BTreeSet::new();
    for (w, count) in [(40, 512), (32, 256)] {
        let mut kept = 0;
        while kept < count {
            let p = draw_prime(w / 2, &mut state);
            let q = draw_prime(w / 2, &mut state);
            let n = p * q;
            if p != q && n.ilog2() + 1 == w && seen.insert(n) {
                writeln!(inputs, "{w}\t{n}").unwrap();
                writeln!(expected, "{w}\t{n}\t{}\t{}\t{}", p.min(q), p.max(q), w / 2).unwrap();
                kept += 1;
            }
        }
    }
    fs::write(format!("{tag}_inputs.tsv"), inputs).unwrap();
    fs::write(format!("{tag}_labels.tsv"), expected).unwrap();
}
pub fn strong_bench(path: &str) {
    let inputs: Vec<u64> = fs::read_to_string(path)
        .unwrap()
        .lines()
        .skip(1)
        .map(|l| l.split_once('\t').unwrap().1.parse().unwrap())
        .collect();
    for arm in 0..SPECIAL_NAMES.len() {
        verify(65519 * 65521, strong(65519 * 65521, arm).0);
    }
    let mut rows = Vec::new();
    for pass in 0..3 {
        for j in 0..inputs.len() {
            let ix = (13 * j + 17 * pass) % inputs.len();
            let n = inputs[ix];
            for slot in 0..SPECIAL_NAMES.len() {
                let arm = (ix + pass + slot) % SPECIAL_NAMES.len();
                let t = Instant::now();
                let (pair, source) = black_box(strong(black_box(n), black_box(arm)));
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
            "{pass}\t{slot}\t{}\t{n}\t{}\t{p}\t{q}\t{source}\t{ex}\t{full}",
            n.ilog2() + 1,
            SPECIAL_NAMES[arm]
        );
    }
}
pub fn strong_setup() {
    #[cfg(location)]
    let now = Instant::now();
    #[cfg(location)]
    {
        let m = shape::Menus::global();
        println!(
            "shape_and_filter\t{}\t{}",
            now.elapsed().as_nanos(),
            m.bytes()
        );
    }
    let now = Instant::now();
    let h = HartTables::global();
    println!(
        "Hart2\t{}\t{}",
        now.elapsed().as_nanos(),
        h.roots.len() * 16 + 1024 + h.trial.len() * 16
    );
    let now = Instant::now();
    let t = tables();
    let modelbytes = t.orders.iter().map(|(_, v)| v.len() * 16).sum::<usize>() + 64 * 256 * 2;
    println!("model_menu\t{}\t{modelbytes}", now.elapsed().as_nanos());
}
pub fn strong_worker() {
    use std::io::{self, BufRead, Write};
    let mut out = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let l = line.unwrap();
        let mut w = l.split_whitespace();
        let a = w.next().unwrap().parse().unwrap();
        let (mut count, mut hash) = (0, 0u64);
        for s in w {
            let n = s.parse().unwrap();
            let (pair, _) = black_box(strong(n, a));
            verify(n, pair);
            count += 1;
            hash = hash.rotate_left(13) ^ pair[0] ^ pair[1].rotate_left(31);
        }
        writeln!(out, "{count} {hash}").unwrap();
        out.flush().unwrap();
    }
}
