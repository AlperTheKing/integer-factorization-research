//! Single-threaded, input-only Yamaquasi Auto with independent result checks.
use std::ffi::{c_int, c_long};
use std::io::{self, BufRead};
use std::time::Instant;
use yamaquasi::{arith::Num, factor, Algo, Preferences, Uint, Verbosity};

#[repr(C)]
struct Timespec { sec: c_long, nsec: c_long }

#[cfg(target_os = "macos")]
const THREAD_CPU: c_int = 16;
#[cfg(target_os = "linux")]
const THREAD_CPU: c_int = 3;

extern "C" {
    fn clock_gettime(clock: c_int, ts: *mut Timespec) -> c_int;
}
#[link(name = "flint")]
extern "C" {
    fn n_is_prime(n: u64) -> c_int;
    fn flint_set_num_threads(count: c_int);
}

fn cpu_ns() -> u64 {
    let mut t = Timespec {sec: 0, nsec: 0};
    assert_eq!(unsafe { clock_gettime(THREAD_CPU, &mut t) }, 0);
    t.sec as u64 * 1_000_000_000 + t.nsec as u64
}

fn valid(n: u128, p: u64, q: u64) -> bool {
    p != q && u128::from(p) * u128::from(q) == n
        && unsafe { n_is_prime(p) != 0 && n_is_prime(q) != 0 }
}

fn solve(n: Uint, words: u128) -> [u64; 2] {
    let mut pref = Preferences::default();
    pref.threads = Some(1);
    pref.verbosity = Verbosity::Silent;
    let factors = factor(n, Algo::Auto, &pref).expect("incomplete factorization");
    let mut pair = [0; 2];
    assert_eq!(factors.len(), pair.len());
    for (f, out) in factors.iter().zip(&mut pair) {
        *out = f.low_u64();
        assert_eq!(Uint::from(*out), *f);
    }
    assert!(valid(words, pair[0], pair[1]));
    pair.sort_unstable();
    pair
}

fn main() {
    unsafe { flint_set_num_threads(1) };
    let stdin = io::stdin();
    let mut lines = stdin.lock().lines();
    assert_eq!(lines.next().unwrap().unwrap(), "seed\tid\tbits\tn_hex\tp_hex\tq_hex");
    println!("seed\tid\tbits\tn_hex\tmethod\tp_hex\tq_hex\tfallback\twall_ns\tcpu_ns");
    let mut count = 0;
    for line in lines {
        let line = line.unwrap();
        let fields: Vec<_> = line.split('\t').collect();
        let [seed, id, bits, hex, p_hex, q_hex] = fields[..] else { panic!("invalid input") };
        let bits = bits.parse::<u32>().unwrap();
        let n = Uint::from_str_radix(hex, 16).unwrap();
        let words = u128::from_str_radix(hex, 16).unwrap();
        let p = u64::from_str_radix(p_hex, 16).unwrap();
        let q = u64::from_str_radix(q_hex, 16).unwrap();
        assert!((72..=104).contains(&bits) && n.bits() == bits && p < q && valid(words, p, q));
        let cpu = cpu_ns();
        let wall = Instant::now();
        let result = solve(n, words);
        let ns = wall.elapsed().as_nanos();
        let cpu = cpu_ns() - cpu;
        assert_eq!(result, [p, q]);
        println!("{seed}\t{id}\t{bits}\t{hex}\tyamaquasi_auto\t{p:x}\t{q:x}\t0\t{ns}\t{cpu}");
        count += 1;
    }
    assert!(count > 0);
}
