//! Input-only Auto/factorint API driver with full-width common primality checks.
use std::ffi::{c_char, c_int, CStr, CString};
use std::io::{self, BufRead};
use std::time::Instant;
use yamaquasi::{factor, Algo, Preferences, Uint, Verbosity};

extern "C" {
    fn race_cpu_ns() -> u64;
    fn race_verify(n: *const c_char, d: *const c_char, q: *mut c_char) -> c_int;
    fn extra_pari_init() -> c_int;
    fn extra_pari_factor(hi: u64, lo: u64, first: *mut c_char, second: *mut c_char) -> c_int;
    fn extra_pari_close();
}

fn pari_pair(n: u128) -> [u128; 2] {
    let mut p = [0 as c_char; 48];
    let mut q = p;
    assert_eq!(
        unsafe { extra_pari_factor((n >> 64) as u64, n as u64, p.as_mut_ptr(), q.as_mut_ptr()) },
        1
    );
    [p, q].map(|a| {
        unsafe { CStr::from_ptr(a.as_ptr()) }
            .to_str()
            .unwrap()
            .parse()
            .unwrap()
    })
}

fn yama_pair(n: u128, threads: usize) -> [u128; 2] {
    let mut prefs = Preferences::default();
    prefs.threads = Some(threads);
    prefs.verbosity = Verbosity::Silent;
    let factors = factor(Uint::from(n), Algo::Auto, &prefs).unwrap();
    assert_eq!(factors.len(), 2);
    [factors[0], factors[1]].map(|f| u128::try_from(f).expect("factor out of range"))
}

fn main() {
    let mode = std::env::args().nth(1).unwrap();
    assert!(matches!(mode.as_str(), "pari1" | "yama1" | "yama2"));
    if mode == "pari1" {
        assert_eq!(unsafe { extra_pari_init() }, 1);
    }
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let start = Instant::now();
        let cpu = unsafe { race_cpu_ns() };
        let n = u128::from_str_radix(&line, 16).unwrap();
        let mut pair = match mode.as_str() {
            "pari1" => pari_pair(n),
            "yama1" => yama_pair(n, 1),
            "yama2" => yama_pair(n, 2),
            _ => unreachable!(),
        };
        pair.sort_unstable();
        let raw = CString::new(line.as_bytes()).unwrap();
        let p = CString::new(format!("{:x}", pair[0])).unwrap();
        let mut check = [0 as c_char; 80];
        assert_eq!(
            unsafe { race_verify(raw.as_ptr(), p.as_ptr(), check.as_mut_ptr()) },
            1
        );
        let q = unsafe { CStr::from_ptr(check.as_ptr()) }.to_str().unwrap();
        assert_eq!(pair[1], u128::from_str_radix(q, 16).unwrap());
        let elapsed = start.elapsed().as_nanos();
        let used = unsafe { race_cpu_ns() } - cpu;
        println!(
            "{mode}\t{line}\t{:x}\t{:x}\t{elapsed}\t{used}",
            pair[0], pair[1]
        );
    }
    if mode == "pari1" {
        unsafe { extra_pari_close() };
    }
}
