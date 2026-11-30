//! Timed complete checks for products with a small, unknown trial divisor.
use std::ffi::{c_char, CStr, CString};
use std::io::{self, BufRead};
use std::time::Instant;

extern "C" {
    fn wide_init(method: u32, library: *const c_char) -> i32;
    fn wide_query(
        method: u32,
        n: *const c_char,
        p: *mut c_char,
        q: *mut c_char,
        pv: *mut i32,
        qv: *mut i32,
    ) -> i32;
    fn wide_cpu_ns() -> u64;
}
fn text(b: &[c_char]) -> &str {
    assert!(b.contains(&0));
    unsafe { CStr::from_ptr(b.as_ptr()) }.to_str().unwrap()
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let help = "usage: runner [VALIDATOR]   default: a4
stdin: N_hex; scan prime divisors through 2047 for a pair of distinct factors
validators: a4, mr128, sqft128, flint, a4_exact, pari
verdicts: 0 composite, 1 proven prime, 2 probable prime, -1 outside this search.";
    if args.len() == 2 && args[1] == "--help" {
        println!("{help}");
        return;
    }
    assert!(args.len() <= 2, "{help}");
    let policy = args.get(1).map(String::as_str).unwrap_or("a4");
    let method = match policy {
        "a4" => 0,
        "mr128" => 1,
        "sqft128" => 2,
        "flint" => 3,
        "a4_exact" => 4,
        "pari" => 5,
        _ => panic!("unknown verifier {policy}"),
    };
    let lib = CString::new(
        std::env::var("A4PAIR_LIB")
            .unwrap_or_else(|_| "/private/tmp/pairproof-a4-01/liba4pair.dylib".into()),
    )
    .unwrap();
    assert_eq!(unsafe { wide_init(method, lib.as_ptr()) }, 1);
    for line in io::stdin().lock().lines() {
        let input = line.unwrap();
        let n = input.trim();
        assert!((1..=4096).contains(&n.len()) && n.bytes().all(|c| c.is_ascii_hexdigit()));
        let cpu = unsafe { wide_cpu_ns() };
        let start = Instant::now();
        let raw = CString::new(n).unwrap();
        let mut p = [0; 8];
        let mut q = vec![0; n.len() + 1];
        let (mut pv, mut qv) = (-1, -1);
        let found = unsafe {
            wide_query(
                method,
                raw.as_ptr(),
                p.as_mut_ptr(),
                q.as_mut_ptr(),
                &mut pv,
                &mut qv,
            )
        };
        let elapsed = start.elapsed().as_nanos();
        let used = unsafe { wide_cpu_ns() } - cpu;
        match found {
            1 => println!(
                "{policy}\t{n}\t{}\t{}\t{elapsed}\t{used}\t{pv}\t{qv}",
                text(&p),
                text(&q)
            ),
            0 => println!("{policy}\t{n}\t-\t-\t{elapsed}\t{used}\t-1\t-1"),
            _ => panic!("invalid input"),
        }
    }
}
