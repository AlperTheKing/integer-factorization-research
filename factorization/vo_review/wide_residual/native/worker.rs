// Fixed-manifest comparison using only each upstream implementation's public operations.
use std::{ffi::c_void, io::{self, BufRead, Write}, ptr, time::Instant};

#[repr(C)]
#[derive(Clone, Copy, Default, PartialEq)]
struct Words([u64; 4]);

impl Words {
    fn small(self) -> Option<u128> {
        (self.0[2] == 0 && self.0[3] == 0).then(|| self.0[0] as u128 | ((self.0[1] as u128) << 64))
    }
}
const FIXTURES: [(Words, u128, u128); 17] = include!(env!("VO_FIXTURE_TABLE"));

#[repr(C)]
struct Params {
    fb_size: i32, m: u32, q_cnt: i32, lp_mult: u32, r2_exp: f64,
    pmin: u32, hart_iters: u32, use_2lp: i32, thresh_slack: f64, max_tiles: i32, allow_neg_k: i32,
}
#[repr(C)]
#[derive(Default)]
struct Stats {
    counts: [u64; 10], fb: u32, m: u32, tiles: u32, k: i32, clocks: [f64; 3],
}
extern "C" {
    fn vo_siqs208_global_init();
    fn fixed_worker_peak_rss() -> i64;
    fn vo_ctx208_create() -> *mut c_void;
    fn vo_ctx208_destroy(ctx: *mut c_void);
    fn vo_siqs208_default_params(bits: i32) -> Params;
    fn vo_siqs208_factor_params(ctx:*mut c_void, n:Words, par:*const Params, stats:*mut Stats) -> Words;
    fn vo_siqs208_factor(ctx:*mut c_void, n:Words, stats:*mut Stats) -> Words;
    fn measure_msiqs(n:Words) -> Words;
    fn u256_divmod(n:Words, f:Words, rem:*mut Words) -> Words;
    fn a4pair_verdict(hi:u64, lo:u64) -> i32;
}
#[derive(Clone, Copy, PartialEq)]
enum Arm { Stock, Wide, Double, Ms }
fn main() {
    let arm = match std::env::args().nth(1).as_deref() {
        Some("vo") => Arm::Stock, Some("wide") => Arm::Wide,
        Some("dlp") => Arm::Double, Some("msiqs") => Arm::Ms,
        _ => panic!("unknown fixed arm"),
    };
    let context = if arm == Arm::Ms { ptr::null_mut() } else {
        unsafe { vo_siqs208_global_init(); let ptr = vo_ctx208_create(); assert!(!ptr.is_null()); ptr }
    };
    let mut par = unsafe { vo_siqs208_default_params(200) };
    assert_eq!((par.lp_mult,par.use_2lp), (26,0));
    if arm == Arm::Wide { par.lp_mult *= 4; }
    if arm == Arm::Double { par.use_2lp = 1; par.r2_exp = 1.5; }
    let stdout = io::stdout();
    let mut out = stdout.lock();
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let (index, purpose) = line.split_once(' ').expect("fixed fixture index and purpose");
        assert!(purpose == "time" || purpose == "work");
        let i = index.parse::<usize>().unwrap();
        let (n, expected_p, expected_q) = FIXTURES[i];
        let mut stats = Stats::default();
        let collect = purpose == "work";
        let stat_ptr = if collect { &mut stats } else { ptr::null_mut() };
        let mut fallback = 0;
        let start = Instant::now();
        let mut factor = unsafe {
            match arm {
                Arm::Stock => vo_siqs208_factor(context, n, stat_ptr),
                Arm::Ms => measure_msiqs(n),
                _ => vo_siqs208_factor_params(context, n, &par, stat_ptr),
            }
        };
        // A failed parameter trial pays for a complete fresh upstream solve.
        // Extraction time includes both attempts. Final-work-only counts are marked.
        if (arm == Arm::Wide || arm == Arm::Double) && (factor.small().is_some_and(|f| f <= 1) || factor == n) {
            fallback = 1;
            factor = unsafe { vo_siqs208_factor(context, n, stat_ptr) };
        }
        let extracted = start.elapsed().as_nanos();
        assert!(factor.small().is_some_and(|f| f > 1));
        let mut rem = Words::default();
        let quotient = unsafe { u256_divmod(n, factor, &mut rem) };
        assert!(rem == Words::default());
        let (a,b) = (factor.small().unwrap(), quotient.small().unwrap());
        let (p,q) = (a.min(b), a.max(b));
        let check = |x:u128| unsafe { a4pair_verdict((x>>64) as u64, x as u64) };
        let (vp,vq) = (check(p), check(q));
        assert!(matches!(vp,1|2) && matches!(vq,1|2));
        let complete = start.elapsed().as_nanos();
        assert_eq!((p,q), (expected_p, expected_q));
        write!(out, "{i}\t{p}\t{q}\t{vp}\t{vq}\t{fallback}\t{extracted}\t{complete}").unwrap();
        for x in stats.counts {
            if collect && arm != Arm::Ms { write!(out,"\t{x}").unwrap(); }
            else { write!(out,"\t").unwrap(); }
        }
        writeln!(out).unwrap(); out.flush().unwrap();
    }
    if !context.is_null() { unsafe { vo_ctx208_destroy(context); } }
    eprintln!("{} maximum resident set size", unsafe { fixed_worker_peak_rss() });
}
