//! A resident two-thread race for one synthetic semiprime at a time.
use std::ffi::{c_char, c_int, c_void, CStr, CString};
use std::io::{self, BufRead};
use std::sync::atomic::{AtomicU8, Ordering};
use std::sync::{mpsc, Arc};
use std::time::Instant;

type Stop = extern "C" fn(*mut c_void) -> c_int;
type Probe = unsafe extern "C" fn(*const c_char, *mut c_char, Stop, *mut c_void) -> c_int;
#[link(name = "racenative")]
extern "C" {
    fn race_qs(n: *const c_char, factor: *mut c_char, stop: Stop, ctx: *mut c_void) -> c_int;
    fn race_ecm(n: *const c_char, factor: *mut c_char, stop: Stop, ctx: *mut c_void) -> c_int;
    fn race_general(n: *const c_char, factor: *mut c_char) -> c_int;
    fn race_long(n: *const c_char, factor: *mut c_char) -> c_int;
    fn race_verify(n: *const c_char, factor: *const c_char, other: *mut c_char) -> c_int;
    fn race_qs_workers(n: *const c_char, factor: *mut c_char, workers: u32) -> c_int;
    fn race_long_workers(n: *const c_char, factor: *mut c_char, workers: u32) -> c_int;
    fn race_cpu_ns() -> u64;
}
const SIEVE: u8 = 1;
const CURVES: u8 = 2;
struct Job {
    n: CString,
    winner: AtomicU8,
    start: Instant,
}
struct Answer {
    p: String,
    q: String,
    ready_ns: u128,
}
extern "C" fn stop(raw: *mut c_void) -> c_int {
    // The caller or queued worker holds an Arc through the entire native call.
    let job = unsafe { &*(raw as *const Job) };
    (job.winner.load(Ordering::Acquire) != 0) as c_int
}
fn output(buf: &[c_char]) -> &str {
    let end = buf
        .iter()
        .position(|&b| b == 0)
        .expect("unterminated native answer");
    let bytes = unsafe { std::slice::from_raw_parts(buf.as_ptr() as *const u8, end + 1) };
    CStr::from_bytes_with_nul(bytes).unwrap().to_str().unwrap()
}
fn verify(job: &Job, who: u8, buf: &[c_char]) -> Answer {
    let mut complement = [0 as c_char; 80];
    assert_eq!(
        unsafe { race_verify(job.n.as_ptr(), buf.as_ptr(), complement.as_mut_ptr()) },
        1
    );
    let (a, b) = (output(buf), output(&complement));
    let (p, q) = if (a.len(), a) < (b.len(), b) {
        (a, b)
    } else {
        (b, a)
    };
    let ready_ns = job.start.elapsed().as_nanos();
    let _ = job
        .winner
        .compare_exchange(0, who, Ordering::AcqRel, Ordering::Acquire);
    Answer {
        p: p.to_owned(),
        q: q.to_owned(),
        ready_ns,
    }
}
fn bounded(job: &Job, who: u8, method: Probe) -> Option<Answer> {
    let mut buf = [0 as c_char; 80];
    let status = unsafe {
        method(
            job.n.as_ptr(),
            buf.as_mut_ptr(),
            stop,
            job as *const Job as *mut c_void,
        )
    };
    match status {
        0 => None,
        1 => Some(verify(job, who, &buf)),
        _ => panic!("native probe failed: {status}"),
    }
}
fn baseline(job: &Job, long: bool) -> Answer {
    let mut buf = [0 as c_char; 80];
    let ok = unsafe {
        if long {
            race_long(job.n.as_ptr(), buf.as_mut_ptr())
        } else {
            race_general(job.n.as_ptr(), buf.as_mut_ptr())
        }
    };
    assert_eq!(ok, 1);
    verify(job, SIEVE, &buf)
}

fn main() {
    let (jobs, queue) = mpsc::sync_channel::<Arc<Job>>(1);
    let (returned, answers) = mpsc::sync_channel(1);
    let worker = std::thread::Builder::new()
        .name(String::from("ECM"))
        .spawn(move || {
            for job in queue {
                returned.send(bounded(&job, CURVES, race_ecm)).unwrap();
            }
        })
        .unwrap();
    for line in io::stdin().lock().lines() {
        let row = line.unwrap();
        let mut it = row.split_whitespace();
        let mode = it.next().unwrap();
        let hex = it.next().unwrap();
        assert!(
            it.next().is_none()
                && (1..=32).contains(&hex.len())
                && hex.bytes().all(|b| b.is_ascii_hexdigit())
        );
        let cpu = unsafe { race_cpu_ns() };
        let job = Arc::new(Job {
            n: CString::new(hex).unwrap(),
            winner: AtomicU8::new(0),
            start: Instant::now(),
        });
        let mut fallback = false;
        let answer = match mode {
            "general" => baseline(&job, false),
            "long" => baseline(&job, true),
            "sieve" => bounded(&job, SIEVE, race_qs).unwrap_or_else(|| {
                fallback = true;
                baseline(&job, false)
            }),
            "serial" => bounded(&job, CURVES, race_ecm)
                .or_else(|| bounded(&job, SIEVE, race_qs))
                .unwrap_or_else(|| {
                    fallback = true;
                    baseline(&job, false)
                }),
            "sieve2" | "long2" => {
                let mut buf = [0 as c_char; 80];
                let ok = unsafe {
                    if mode == "long2" {
                        race_long_workers(job.n.as_ptr(), buf.as_mut_ptr(), 2)
                    } else {
                        race_qs_workers(job.n.as_ptr(), buf.as_mut_ptr(), 2)
                    }
                };
                assert_eq!(ok, 1);
                verify(&job, SIEVE, &buf)
            }
            "race" => {
                jobs.send(Arc::clone(&job)).unwrap();
                let qs = bounded(&job, SIEVE, race_qs);
                // Never let a canceled job or a loser that found no split spill into the next query.
                let ecm = answers.recv().unwrap();
                match job.winner.load(Ordering::Acquire) {
                    CURVES => ecm.expect("missing verified ECM result"),
                    SIEVE => qs.expect("missing verified sieve result"),
                    0 => {
                        fallback = true;
                        baseline(&job, false)
                    }
                    _ => unreachable!(),
                }
            }
            _ => panic!("unknown mode"),
        };
        let ns = job.start.elapsed().as_nanos();
        let cpu = unsafe { race_cpu_ns() } - cpu;
        println!(
            "{mode}\t{hex}\t{}\t{}\t{ns}\t{cpu}\t{}\t{}\t{}",
            answer.p,
            answer.q,
            answer.ready_ns,
            job.winner.load(Ordering::Relaxed),
            u8::from(fallback)
        );
    }
    drop(jobs);
    worker.join().unwrap();
}
