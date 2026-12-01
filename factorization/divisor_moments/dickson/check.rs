use std::env;
use std::fs;

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn prime(p: u64) -> bool {
    p >= 2 && (2..).take_while(|i| i * i <= p).all(|i| p % i != 0)
}

// Count ordered pairs of distinct inputs with the same output.
fn moment(p: u64, m: u64) -> u64 {
    let mut nonexceptional = 0;
    let mut plus = 0;
    let mut minus = 0;
    for size in [p - 1, p + 1] {
        let g = gcd(size, m);
        let image = size / g;
        let even = u64::from(image % 2 == 0);
        nonexceptional += (image - 1 - even) / 2 * g * (g - 1);
        plus += g;
        minus += g * even;
    }
    let (plus, minus) = (plus / 2, minus / 2);
    nonexceptional + plus * plus.saturating_sub(1) + minus * minus.saturating_sub(1)
}

fn verify_moments() {
    let mut cases = 0;
    for p in (3..=509).filter(|&p| prime(p)) {
        let mut prev = vec![2; p as usize];
        let mut cur: Vec<_> = (0..p).collect();
        for m in 1..=128 {
            let mut fibers = vec![0u64; p as usize];
            for &v in &cur {
                fibers[v as usize] += 1;
            }
            let counted = fibers.iter().map(|&v| v * v.saturating_sub(1)).sum::<u64>();
            assert_eq!(counted, moment(p, m), "p={p} m={m}");
            for x in 0..p as usize {
                prev[x] = (x as u64 * cur[x] + p - prev[x]) % p;
            }
            std::mem::swap(&mut prev, &mut cur);
            cases += 1;
        }
    }
    eprintln!("verified_moments\t{cases}");
    for m in 3..=840u64 {
        let tau = (1..=m).filter(|d| m % d == 0).count() as u64;
        let s = u64::from(u64::BITS - (m - 1).leading_zeros());
        assert_eq!(4 * (tau - 1) >= (s + 1).pow(2), m == 840);
    }
}

fn mix(mut x: u64) -> u64 {
    x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
    x ^ (x >> 31)
}

fn first_repeat(
    p: u64,
    start: u64,
    shift: u64,
    k: usize,
    dickson: bool,
    seen: &mut [usize],
    stamp: usize,
) -> u64 {
    let mut x = start;
    let mut steps = 0;
    let inner_offset = if dickson { p - 2 } else { 0 };
    let outer_offset = if dickson { shift } else { (shift + p - 2) % p };
    while seen[x as usize] != stamp {
        seen[x as usize] = stamp;
        for _ in 0..k {
            x = (x * x + inner_offset) % p;
        }
        x = (x + outer_offset) % p;
        steps += 1;
    }
    steps
}

#[derive(Default)]
struct Totals {
    steps: [[u64; 7]; 2],
    runs: u64,
}

fn main() {
    verify_moments();
    let source = fs::read_to_string(env::args().nth(1).expect("input manifest")).unwrap();
    let mut totals: [Totals; 4] = std::array::from_fn(|_| Totals::default());
    for row in source.lines().skip(1) {
        let values: Vec<u64> = row.split_whitespace().map(|s| s.parse().unwrap()).collect();
        let (n, p, q) = (values[1], values[2], values[3]);
        assert!(p * q == n && p != q && prime(p) && prime(q));
        for r in [p, q] {
            let mut seen = vec![0; r as usize];
            for j in 0..32usize {
                let seed = n ^ (j as u64).wrapping_mul(0x9e3779b97f4a7c15);
                let start = (mix(seed ^ 123) % n) % r;
                let c = (mix(seed ^ 479) % n) % r;
                let member = [
                    true,
                    r % 16 == 1 || r % 16 == 15,
                    r % 128 == 1,
                    r % 128 == 127,
                ];
                for (group, &keep) in member.iter().enumerate() {
                    totals[group].runs += u64::from(keep);
                }
                for (arm, dickson) in [true, false].into_iter().enumerate() {
                    for k in 1..=7 {
                        let len =
                            first_repeat(r, start, c, k, dickson, &mut seen, 14 * j + 7 * arm + k);
                        for (group, &keep) in member.iter().enumerate() {
                            if keep {
                                totals[group].steps[arm][k - 1] += len;
                            }
                        }
                    }
                }
            }
        }
    }
    println!("class\tmap\tk\tdegree\tprime_seed_runs\tmap_calls\tcalls_ratio\tw0_ratio\tw05_ratio\tw1_ratio");
    for (label, totals) in ["all", "pm1mod16", "plus1mod128", "minus1mod128"]
        .into_iter()
        .zip(totals)
    {
        assert_eq!(totals.steps[0][0], totals.steps[1][0]);
        for (arm, map) in ["Dickson", "power"].into_iter().enumerate() {
            for (i, steps) in totals.steps[arm].iter().enumerate() {
                let k = i + 1;
                let ratio = *steps as f64 / totals.steps[0][0] as f64;
                println!(
                    "{label}\t{map}\t{k}\t{}\t{}\t{steps}\t{ratio:.5}\t{:.5}\t{:.5}\t{:.5}",
                    1usize << k,
                    totals.runs,
                    ratio * k as f64,
                    ratio * (k as f64 + 0.5) / 1.5,
                    ratio * (k + 1) as f64 / 2.0
                );
            }
        }
    }
}
