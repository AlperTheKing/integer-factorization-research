// Runner for the predeclared determinant experiment and independent small-box QA.
mod box_search;
use box_search::{scan, BoxSpec, Stats};
use std::ffi::{c_char, CStr, CString};
use std::io::{self, BufRead};
use std::time::Instant;

extern "C" {
    fn sunit_reference(hex: *const c_char, buffer: *mut c_char) -> i32;
    fn n_is_prime(p: u64) -> i32;
}

fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    assert!(args.len() == 1 && matches!(args[0].as_str(), "box" | "baseline"));
    let arm = &args[0];
    let mut spec = None;
    println!("n_hex\tbits\tarm\trows\teligible\trank\tdependencies\tsplitting_dependencies\tnative\tp_hex\tq_hex\tsetup_ns\tsearch_ns\tservice_ns");
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let hex = CString::new(line.trim()).unwrap();
        let n = u128::from_str_radix(hex.to_str().unwrap(), 16).unwrap();
        let start = Instant::now();
        let (mut setup_ns, mut search_ns) = (0, 0);
        let mut result = Stats::default();
        if arm == "box" {
            let prepared = spec.get_or_insert_with(|| {
                let setup = Instant::now();
                let value = BoxSpec::new(4, 4096);
                setup_ns = setup.elapsed().as_nanos();
                value
            });
            let scan_start = Instant::now();
            result = scan(n, prepared);
            search_ns = scan_start.elapsed().as_nanos();
        }
        let native = result.factor.is_some();
        let p = result.factor.unwrap_or_else(|| {
            let mut buffer = [0; 40];
            assert_eq!(
                unsafe { sunit_reference(hex.as_ptr(), buffer.as_mut_ptr()) },
                1
            );
            let p = unsafe { CStr::from_ptr(buffer.as_ptr()) }.to_str().unwrap();
            u128::from_str_radix(p, 16).unwrap()
        });
        assert!(p > 1 && p < n && n % p == 0);
        let q = n / p;
        let (p, q) = (p.min(q), p.max(q));
        if native {
            assert!(
                p != q
                    && unsafe {
                        n_is_prime(p.try_into().unwrap()) != 0
                            && n_is_prime(q.try_into().unwrap()) != 0
                    }
            );
        }
        let elapsed = start.elapsed().as_nanos();
        println!("{n:x}\t{}\t{arm}\t{}\t{}\t{}\t{}\t{}\t{}\t{p:x}\t{q:x}\t{setup_ns}\t{search_ns}\t{elapsed}",
            128-n.leading_zeros(),result.total,result.eligible,result.rank,result.deps,result.splitting_deps,u8::from(native));
    }
}
