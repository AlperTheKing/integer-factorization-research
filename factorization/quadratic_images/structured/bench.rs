use std::collections::BTreeMap;
use std::hint::black_box;
use std::io::{BufWriter, Write};
use std::time::Instant;

#[repr(C)]
#[derive(Default)]
struct NativeFactors {
    count: i32,
    exponents: [i32; 15],
    primes: [u64; 15],
}

#[link(name = "flint")]
unsafe extern "C" {
    fn n_factor(factors: *mut NativeFactors, n: u64, proved: i32);
    fn n_is_prime(n: u64) -> i32;
}

#[link(name = "a4pair")]
unsafe extern "C" {
    fn a4pair_verdict(hi: u64, lo: u64) -> i32;
}

type Factors = Vec<(u64, u32)>;
const ORDINARY: [u64; 8] = [1, 5, 7, 11, 13, 17, 19, 23];
const QUARTIC: [u64; 2] = [1, 23];
const ORDERS: [[usize; 3]; 6] =
    [[0, 1, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0], [0, 2, 1], [1, 0, 2]];
const NAMES: [&str; 3] = ["wheel", "quartic", "flint"];

fn value(t: u64) -> u64 {
    let s = t * t;
    s * (s - 10) + 1
}

fn flint(n: u64) -> Factors {
    let mut raw = NativeFactors::default();
    unsafe { n_factor(&mut raw, n, 1) };
    let mut factors: Factors = (0..raw.count as usize)
        .map(|i| (raw.primes[i], raw.exponents[i] as u32))
        .collect();
    factors.sort_unstable();
    factors
}

fn prime(n: u64) -> bool {
    unsafe { n_is_prime(n) != 0 }
}

fn extract_prime(rem: &mut u64, p: u64, factors: &mut Factors) {
    let mut exponent = 0;
    while rem.is_multiple_of(p) {
        *rem /= p;
        exponent += 1;
    }
    factors.push((p, exponent));
}

fn wheel<const S: usize>(n: u64, residues: &[u64; S]) -> Factors {
    let mut rem = n;
    let mut factors = Vec::new();
    for p in [2, 3] {
        if rem.is_multiple_of(p) {
            extract_prime(&mut rem, p, &mut factors);
        }
    }
    if rem == 1 {
        return factors;
    }
    if prime(rem) {
        factors.push((rem, 1));
        return factors;
    }
    let mut limit = rem.isqrt();
    let mut block = 0;
    'trial: loop {
        for residue in residues {
            let d = block + residue;
            if d == 1 {
                continue;
            }
            if d > limit {
                break 'trial;
            }
            if rem.is_multiple_of(d) {
                extract_prime(&mut rem, d, &mut factors);
                if rem == 1 || prime(rem) {
                    break 'trial;
                }
                limit = rem.isqrt();
            }
        }
        block += 24;
    }
    if rem > 1 {
        factors.push((rem, 1));
    }
    factors
}

fn factor(arm: usize, n: u64) -> Factors {
    match arm {
        0 => wheel(n, &ORDINARY),
        1 => {
            let t = n.isqrt().isqrt() + 1;
            if t >= 4 && t.is_multiple_of(2) && value(t) == n {
                wheel(n, &QUARTIC)
            } else {
                wheel(n, &ORDINARY)
            }
        }
        2 => flint(n),
        _ => unreachable!(),
    }
}

fn check_output(n: u64, factors: &Factors) {
    let mut product = 1u64;
    for &(p, e) in factors {
        assert!(matches!(unsafe { a4pair_verdict(0, p) }, 1 | 2));
        product = product.checked_mul(p.checked_pow(e).unwrap()).unwrap();
    }
    assert_eq!(product, n);
}

fn sieve(limit: usize) -> Vec<u64> {
    let mut composite = vec![false; limit + 1];
    let mut primes = Vec::new();
    for i in 2..=limit {
        if !composite[i] {
            primes.push(i as u64);
            if i <= limit / i {
                for j in (i * i..=limit).step_by(i) {
                    composite[j] = true;
                }
            }
        }
    }
    primes
}

fn random(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e3779b97f4a7c15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}

fn main() {
    let ts: Vec<u64> = (64..=2048).step_by(2).collect();
    let mut references = Vec::new();
    let mut verdicts = BTreeMap::new();
    let prime_list = sieve(value(2048).isqrt() as usize);
    for &t in &ts {
        let n = value(t);
        let factors = flint(n);
        check_output(n, &factors);
        assert!(factors.windows(2).all(|w| w[0].0 < w[1].0));
        for &(p, e) in &factors {
            assert!(e > 0 && p > 1 && matches!(p % 24, 1 | 23));
            verdicts.entry(p).or_insert_with(|| {
                assert!(prime_list.iter().copied().take_while(|q| q * q <= p)
                    .all(|q| !p.is_multiple_of(q)));
                unsafe { a4pair_verdict(0, p) }
            });
        }
        references.push(factors);
    }
    for arm in 0..3 {
        check_output(value(32), &factor(arm, value(32)));
    }
    let mut rows = Vec::with_capacity(6 * 3 * ts.len());
    let mut state = 0xac4a5eed12345678;
    for pass in 0..6 {
        let mut indices: Vec<usize> = (0..ts.len()).collect();
        for end in (1..indices.len()).rev() {
            let j = (random(&mut state) % (end as u64 + 1)) as usize;
            indices.swap(j, end);
        }
        for i in indices {
            let t = ts[i];
            let n = value(t);
            for arm in ORDERS[(pass + i) % ORDERS.len()] {
                let begin = Instant::now();
                let factors = factor(black_box(arm), black_box(n));
                let kernel = begin.elapsed().as_nanos();
                check_output(black_box(n), black_box(&factors));
                let total = begin.elapsed().as_nanos();
                assert_eq!(factors, references[i]);
                rows.push((pass, t, n, arm, kernel, total));
            }
        }
    }
    let mut out = BufWriter::new(std::io::stdout().lock());
    writeln!(out, "pass\tt\tn\tarm\tkernel_ns\ttotal_ns").unwrap();
    for (pass, t, n, arm, kernel, total) in rows {
        writeln!(out, "{pass}\t{t}\t{n}\t{}\t{kernel}\t{total}", NAMES[arm]).unwrap();
    }
    let path = std::env::args_os().nth(1).expect("factor table path");
    let mut out = BufWriter::new(std::fs::File::create(path).unwrap());
    writeln!(out, "t\tn\tprime_power_a4").unwrap();
    for (t, factors) in ts.into_iter().zip(references) {
        let encoded: Vec<_> = factors.iter().map(|&(p,e)| format!("{p}^{e}@{}", verdicts[&p])).collect();
        writeln!(out, "{t}\t{}\t{}", value(t), encoded.join(",")).unwrap();
    }
}
