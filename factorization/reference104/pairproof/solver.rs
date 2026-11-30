//! Complete semiprime factorization with a common, exact prime-pair verifier.
use std::ffi::{c_char, c_void, CStr, CString};
use std::io::{self, BufRead};
use std::sync::{
    atomic::{AtomicU8, Ordering},
    mpsc, Arc,
};
use std::time::Instant;

type Stop = extern "C" fn(*mut c_void) -> i32;
type Probe = unsafe extern "C" fn(*const c_char, *mut c_char, Stop, *mut c_void) -> i32;
type Pair = (u128, u128);

#[link(name = "racenative")]
extern "C" {
    fn race_qs(n: *const c_char, f: *mut c_char, stop: Stop, ctx: *mut c_void) -> i32;
    fn race_ecm(n: *const c_char, f: *mut c_char, stop: Stop, ctx: *mut c_void) -> i32;
    fn race_general_workers(n: *const c_char, f: *mut c_char, cap: u32) -> i32;
    fn race_qs_workers(n: *const c_char, f: *mut c_char, cap: u32) -> i32;
    fn race_long_workers(n: *const c_char, f: *mut c_char, cap: u32) -> i32;
    fn race_cpu_ns() -> u64;
}
extern "C" {
    fn solver_init(proof: i32, library: *const c_char, a4_path: *const c_char);
    fn solver_prepare(engine: u32, directory: *const c_char);
    fn solver_pair(engine: u32, cap: u32, hi: u64, lo: u64, p: *mut c_char, q: *mut c_char) -> i32;
    fn solver_prime(proof: i32, hi: u64, lo: u64) -> i32;
}
const BOUND: u128 = 3_317_044_064_679_887_385_961_981;

fn proven(proof: i32, p: u128) -> bool {
    // Strict inequality is crucial at the first simultaneous strong pseudoprime.
    let method = match proof {
        4 | 5 | 10 if p < BOUND => 0,
        4 => 1,
        5 => 3,
        10 => 6,
        _ => proof,
    };
    unsafe { solver_prime(method, (p >> 64) as u64, p as u64) == 1 }
}

fn verify(proof: i32, n: u128, factor: u128, reported: Option<u128>) -> Pair {
    assert!(factor > 1 && factor < n && n % factor == 0);
    let other = n / factor;
    if let Some(q) = reported {
        assert_eq!(q, other);
    }
    let pair = (factor.min(other), factor.max(other));
    assert!(pair.0 != pair.1 && proven(proof, pair.0) && proven(proof, pair.1));
    pair
}

fn decode(buffer: &[c_char; 80]) -> u128 {
    assert!(buffer.contains(&0));
    let text = unsafe { CStr::from_ptr(buffer.as_ptr()) }.to_str().unwrap();
    u128::from_str_radix(text, 16).unwrap()
}
struct Job {
    n: u128,
    raw: CString,
    proof: i32,
    winner: AtomicU8,
}

extern "C" fn stop(arg: *mut c_void) -> i32 {
    let work = unsafe { &*arg.cast::<Job>() };
    (work.winner.load(Ordering::Acquire) != 0) as i32
}

fn probe(work: &Job, tag: u8, f: Probe) -> Option<Pair> {
    let mut out = [0; 80];
    match unsafe {
        f(
            work.raw.as_ptr(),
            out.as_mut_ptr(),
            stop,
            (work as *const Job).cast_mut().cast(),
        )
    } {
        0 => None,
        1 => {
            let result = verify(work.proof, work.n, decode(&out), None);
            let _ = work
                .winner
                .compare_exchange(0, tag, Ordering::AcqRel, Ordering::Acquire);
            Some(result)
        }
        status => panic!("factor probe failed with {status}"),
    }
}

fn native(work: &Job, plan: &str, cap: u32) -> Pair {
    let mut out = [0; 80];
    let f = match plan {
        "sieve" => race_qs_workers,
        "long" => race_long_workers,
        "general" => race_general_workers,
        _ => unreachable!(),
    };
    assert_eq!(unsafe { f(work.raw.as_ptr(), out.as_mut_ptr(), cap) }, 1);
    verify(work.proof, work.n, decode(&out), None)
}

fn reference(plan: &str) -> Option<(u32, u32)> {
    match plan {
        "stock1" => Some((0, 1)),
        "stock2" => Some((0, 2)),
        "retained1" => Some((1, 1)),
        "retained2" => Some((1, 2)),
        "msiqs1" => Some((2, 1)),
        "flint1" => Some((3, 1)),
        "parifactor1" => Some((4, 1)),
        _ => None,
    }
}

fn setting(key: &str, default: &str) -> CString {
    CString::new(std::env::var(key).unwrap_or_else(|_| default.to_owned())).unwrap()
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    let help = "usage: runner [VALIDATOR]   default: a4
stdin: ENGINE N_hex (or replay N_hex P_hex Q_hex); distinct semiprime inputs through 128 bits
A4, a4_guard, SQFT128 and MR128 may accept probable primes; a4_exact requires an exact decision.";
    if args.len() == 2 && args[1] == "--help" {
        println!("{help}");
        return;
    }
    assert!(args.len() <= 2, "{help}");
    let proof = match args.get(1).map(String::as_str).unwrap_or("a4") {
        "flint" => 0,
        "pari" => 1,
        "candidate" => 2,
        "stockproof" => 3,
        "pari_guard" => 4,
        "stock_guard" => 5,
        "a4" => 6,
        "a4_exact" => 7,
        "mr128" => 8,
        "sqft128" => 9,
        "a4_guard" => 10,
        _ => panic!("unknown proof method"),
    };
    let path = if proof == 2 || proof == 7 {
        setting(
            "PAIRPROOF_LIB",
            "/private/tmp/pairproof-final-01/libpairproof.dylib",
        )
    } else {
        setting(
            "STOCKPROOF_LIB",
            "/private/tmp/pairproof-stock-01/libstockproof.dylib",
        )
    };
    let dir = setting("PAIRPROOF_REFERENCES", "/private/tmp/parallel-ref-01");
    let a4 = setting("A4PAIR_LIB", "/private/tmp/pairproof-a4-01/liba4pair.dylib");
    unsafe { solver_init(proof, path.as_ptr(), a4.as_ptr()) };
    let (send, recv) = mpsc::sync_channel::<Arc<Job>>(1);
    let (publish, results) = mpsc::sync_channel(1);
    let mut worker = None;
    let mut receiver = Some(recv);
    let mut publisher = Some(publish);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut fields = line.split_whitespace();
        let mode = fields.next().unwrap();
        let hex = fields.next().unwrap();
        assert!((1..=32).contains(&hex.len()));
        let provider = reference(mode);
        if let Some((id, _)) = provider {
            unsafe { solver_prepare(id, dir.as_ptr()) };
        }
        if matches!(mode, "race" | "switch") && worker.is_none() {
            let queue = receiver.take().unwrap();
            let finished = publisher.take().unwrap();
            worker = Some(std::thread::spawn(move || {
                for job in queue {
                    finished.send(probe(&job, 2, race_ecm)).unwrap();
                }
            }));
        }
        let cpu = unsafe { race_cpu_ns() };
        let start = Instant::now();
        let n = u128::from_str_radix(hex, 16).unwrap();
        let work = Arc::new(Job {
            n,
            raw: CString::new(hex).unwrap(),
            proof,
            winner: AtomicU8::new(0),
        });
        let answer = if let Some((id, cap)) = provider {
            let mut p = [0; 80];
            let mut q = [0; 80];
            assert_eq!(
                unsafe {
                    solver_pair(
                        id,
                        cap,
                        (n >> 64) as u64,
                        n as u64,
                        p.as_mut_ptr(),
                        q.as_mut_ptr(),
                    )
                },
                1
            );
            verify(proof, n, decode(&p), Some(decode(&q)))
        } else {
            match mode {
                "sieve1" => native(&work, "sieve", 1),
                "sieve2" => native(&work, "sieve", 2),
                "long2" => native(&work, "long", 2),
                "switch" if n.ilog2() + 1 > 112 => native(&work, "general", 2),
                "race" | "switch" => {
                    send.send(Arc::clone(&work)).unwrap();
                    let sieve = probe(&work, 1, race_qs);
                    let curves = results.recv().unwrap();
                    match work.winner.load(Ordering::Acquire) {
                        1 => sieve.unwrap(),
                        2 => curves.unwrap(),
                        0 => native(&work, "general", 1),
                        _ => unreachable!(),
                    }
                }
                "replay" => {
                    let p = u128::from_str_radix(fields.next().unwrap(), 16).unwrap();
                    let q = u128::from_str_radix(fields.next().unwrap(), 16).unwrap();
                    verify(proof, n, p, Some(q))
                }
                _ => panic!("unknown engine {mode}"),
            }
        };
        let elapsed = start.elapsed().as_nanos();
        let used = unsafe { race_cpu_ns() } - cpu;
        assert!(fields.next().is_none());
        println!(
            "{mode}\t{hex}\t{:x}\t{:x}\t{elapsed}\t{used}",
            answer.0, answer.1
        );
    }
    drop(send);
    if let Some(w) = worker {
        w.join().unwrap();
    }
}
