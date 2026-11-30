// Compare complete smoothness masks on prepared unsigned quotient batches.
#[path = "norm_batch.rs"]
mod batch;
use std::{
    hint::black_box,
    io::{self, BufRead},
    time::Instant,
};

struct Trial {
    primes: Vec<u32>,
    odd: Vec<(u64, u64, u64)>,
    two: bool,
}
impl Trial {
    fn new(base: &[u32]) -> Self {
        let odd = base
            .iter()
            .copied()
            .filter(|p| *p > 2)
            .map(|p| {
                let p = u64::from(p);
                let mut inv = 1_u64;
                for _ in 0..6 {
                    inv = inv.wrapping_mul(2_u64.wrapping_sub(p.wrapping_mul(inv)));
                }
                assert_eq!(p.wrapping_mul(inv), 1);
                (p, inv, u64::MAX / p)
            })
            .collect();
        Self {
            primes: base.to_vec(),
            odd,
            two: base.first() == Some(&2),
        }
    }
    fn smooth(&self, mut n: u64) -> bool {
        if n == 0 {
            return false;
        }
        if self.two {
            n >>= n.trailing_zeros();
        }
        for &(p, inv, limit) in &self.odd {
            if p * p > n {
                return n == 1
                    || (n <= u64::from(*self.primes.last().unwrap())
                        && self.primes.binary_search(&(n as u32)).is_ok());
            }
            loop {
                let quotient = n.wrapping_mul(inv);
                if quotient > limit {
                    break;
                }
                n = quotient;
            }
        }
        n == 1
    }
}

fn main() {
    let mode = std::env::args().nth(1).unwrap();
    let repeats: usize = std::env::args().nth(2).unwrap().parse().unwrap();
    let mut stdin = io::stdin().lock().lines().map(Result::unwrap);
    let base = stdin
        .next()
        .unwrap()
        .split_whitespace()
        .map(|v| v.parse().unwrap())
        .collect::<Vec<u32>>();
    let data: Vec<Vec<u64>> = stdin
        .map(|line| {
            line.split_whitespace()
                .map(|v| v.parse().unwrap())
                .collect()
        })
        .collect();
    assert!(!base.is_empty() && !data.is_empty() && data.iter().all(|a| !a.is_empty()));
    let prepared = Trial::new(&base);
    let screen = unsafe { batch::norm_screen_new(base.as_ptr(), base.len()) };
    assert!(!screen.is_null());
    let mut output = vec![0; data.iter().map(Vec::len).max().unwrap()];
    let mut hits = 0_u64;
    let start = Instant::now();
    for _ in 0..repeats {
        for ns in black_box(&data) {
            let verdicts = &mut output[..ns.len()];
            match mode.as_str() {
                "gmp" => unsafe {
                    assert_eq!(
                        0,
                        batch::norm_screen_test(
                            screen,
                            ns.as_ptr(),
                            verdicts.as_mut_ptr(),
                            ns.len()
                        )
                    );
                },
                "reciprocal" => {
                    for (out, &v) in verdicts.iter_mut().zip(ns) {
                        *out = prepared.smooth(v) as u8;
                    }
                }
                "verify" => unsafe {
                    assert_eq!(
                        0,
                        batch::norm_screen_test(
                            screen,
                            ns.as_ptr(),
                            verdicts.as_mut_ptr(),
                            ns.len()
                        )
                    );
                    assert!(ns
                        .iter()
                        .zip(verdicts.iter())
                        .all(|(&n, &v)| (prepared.smooth(n) as u8) == v));
                },
                _ => panic!("unknown method"),
            };
            hits += black_box(verdicts)
                .iter()
                .map(|&v| u64::from(v))
                .sum::<u64>();
        }
    }
    let wall = start.elapsed().as_nanos();
    unsafe {
        batch::norm_screen_free(screen);
    }
    println!("{hits} {wall}");
}
