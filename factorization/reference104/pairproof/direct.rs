//! Single-threaded native factorization with the library's own exactness contract.
use std::ffi::{c_char, c_int, CStr};
use std::io::{self, BufRead};
use std::time::Instant;

extern "C" {
    fn direct_start(engine: u32) -> c_int;
    fn direct_cpu_ns() -> u64;
    fn solver_pair(engine: u32, threads: u32, hi: u64, lo: u64,
                   p: *mut c_char, q: *mut c_char) -> c_int;
}

fn decode(buffer: &[c_char; 80]) -> u128 {
    assert!(buffer.contains(&0));
    let digits = unsafe { CStr::from_ptr(buffer.as_ptr()) }.to_str().unwrap();
    u128::from_str_radix(digits, 16).unwrap()
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    assert_eq!(args.len(), 2, "usage: runner flint|pari; one hex integer per line");
    let engine = match args[1].as_str() {
        "flint" => 3,
        "pari" => 4,
        _ => panic!("input engine must be flint or pari"),
    };
    assert_eq!(unsafe { direct_start(engine) }, 1);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let hex = line.trim();
        let cpu = unsafe { direct_cpu_ns() };
        let clock = Instant::now();
        let n = u128::from_str_radix(hex, 16).expect("expected up to 128 unsigned bits");
        let (mut p, mut q) = ([0; 80], [0; 80]);
        let ok = unsafe {
            solver_pair(engine, 1, (n >> 64) as u64, n as u64, p.as_mut_ptr(), q.as_mut_ptr())
        };
        assert_eq!(ok, 1, "expected a product of two distinct primes");
        let (p, q) = (decode(&p), decode(&q));
        let pair = (p.min(q), p.max(q));
        assert!(pair.0 >= 2 && pair.0 < pair.1 && p.checked_mul(q) == Some(n));
        let wall = clock.elapsed().as_nanos();
        let used = unsafe { direct_cpu_ns() } - cpu;
        println!("{}\t{hex}\t{:x}\t{:x}\t{wall}\t{used}", args[1], pair.0, pair.1);
    }
}
