//! Hand one SIQS worker's polynomial batch to the same thread that searched for small factors.
use std::ffi::{c_char, c_int, c_void, CString};
use std::io::{self, BufRead};
use std::sync::atomic::{AtomicU8, Ordering};
use std::sync::{mpsc, Arc, Condvar, Mutex};
use std::time::Instant;

type Stop = extern "C" fn(*mut c_void) -> c_int;
type Work = unsafe extern "C" fn(*mut c_void) -> *mut c_void;
type Submit = extern "C" fn(*mut c_void, Work, *mut c_void);
type Finish = extern "C" fn(*mut c_void) -> c_int;
#[link(name = "racenative")]
extern "C" {
    fn race_ecm(n: *const c_char, out: *mut c_char, stop: Stop, ctx: *mut c_void) -> c_int;
    fn race_qs(n: *const c_char, out: *mut c_char, stop: Stop, ctx: *mut c_void) -> c_int;
    fn race_general_workers(n: *const c_char, out: *mut c_char, workers: u32) -> c_int;
    fn race_verify(n: *const c_char, d: *const c_char, other: *mut c_char) -> c_int;
    fn race_cpu_ns() -> u64;
}
#[link(name = "joinnative")]
extern "C" {
    fn race_join_native(
        n: *const c_char,
        out: *mut c_char,
        stop: Stop,
        offer: Submit,
        finish: Finish,
        ctx: *mut c_void,
        stats: *mut u64,
    ) -> c_int;
}

const SIEVE: u8 = 1;
const CURVES: u8 = 2;
enum Slot {
    Empty,
    Offered(Work, usize),
    Running,
    Done,
}
struct Mailbox {
    slot: Slot,
    closed: bool,
}
struct Job {
    n: CString,
    winner: AtomicU8,
    mailbox: Mutex<Mailbox>,
    changed: Condvar,
    start: Instant,
}
struct Answer {
    p: String,
    q: String,
    time: u128,
}

// All three callbacks run while the owner holds an Arc to this job. The solver
// keeps the pointed-to native sieve workspace alive until finish() returns.
fn job<'a>(ctx: *mut c_void) -> &'a Job {
    unsafe { &*(ctx as *const Job) }
}
extern "C" fn stop(ctx: *mut c_void) -> c_int {
    (job(ctx).winner.load(Ordering::Acquire) != 0) as c_int
}
extern "C" fn submit(ctx: *mut c_void, work: Work, arg: *mut c_void) {
    let owner = job(ctx);
    let mut box_ = owner.mailbox.lock().unwrap();
    assert!(matches!(box_.slot, Slot::Empty) && !box_.closed);
    box_.slot = Slot::Offered(work, arg as usize);
    owner.changed.notify_one();
}
extern "C" fn finish(ctx: *mut c_void) -> c_int {
    let owner = job(ctx);
    let mut box_ = owner.mailbox.lock().unwrap();
    loop {
        match box_.slot {
            Slot::Offered(..) => {
                box_.slot = Slot::Empty;
                return 0;
            }
            Slot::Running => box_ = owner.changed.wait(box_).unwrap(),
            Slot::Done => {
                box_.slot = Slot::Empty;
                return 1;
            }
            Slot::Empty => panic!("finish without an offered polynomial batch"),
        }
    }
}
impl Job {
    fn ctx(&self) -> *mut c_void {
        self as *const Self as *mut c_void
    }
    fn verified(&self, tag: u8, factor: &[c_char]) -> Answer {
        let mut other = [0 as c_char; 80];
        assert_eq!(
            unsafe { race_verify(self.n.as_ptr(), factor.as_ptr(), other.as_mut_ptr()) },
            1
        );
        fn number(chars: &[c_char]) -> String {
            let end = chars
                .iter()
                .position(|&c| c == 0)
                .expect("native answer missing terminator");
            String::from_utf8(chars[..end].iter().map(|&c| c as u8).collect()).unwrap()
        }
        let (mut p, mut q) = (number(factor), number(&other));
        if (p.len(), &p) > (q.len(), &q) {
            std::mem::swap(&mut p, &mut q);
        }
        let time = self.start.elapsed().as_nanos();
        let _ = self
            .winner
            .compare_exchange(0, tag, Ordering::AcqRel, Ordering::Acquire);
        Answer { p, q, time }
    }
    fn helper(&self, curves: bool) -> Option<Answer> {
        let mut answer = None;
        if curves {
            let mut out = [0 as c_char; 80];
            match unsafe { race_ecm(self.n.as_ptr(), out.as_mut_ptr(), stop, self.ctx()) } {
                1 => answer = Some(self.verified(CURVES, &out)),
                0 => {}
                code => panic!("curve provider returned {code}"),
            }
        }
        let mut box_ = self.mailbox.lock().unwrap();
        while !box_.closed && answer.is_none() {
            match box_.slot {
                Slot::Offered(work, arg) => {
                    box_.slot = Slot::Running;
                    drop(box_);
                    // Exactly one helper owns this task. Native finish cannot
                    // reclaim its stack or work buffers until Done is published.
                    unsafe {
                        work(arg as *mut c_void);
                    }
                    box_ = self.mailbox.lock().unwrap();
                    assert!(matches!(box_.slot, Slot::Running));
                    box_.slot = Slot::Done;
                    self.changed.notify_one();
                }
                _ => box_ = self.changed.wait(box_).unwrap(),
            }
        }
        answer
    }
    fn close(&self) {
        let mut box_ = self.mailbox.lock().unwrap();
        assert!(matches!(box_.slot, Slot::Empty));
        box_.closed = true;
        self.changed.notify_one();
    }
}
fn main() {
    let (tx, rx) = mpsc::sync_channel::<(Arc<Job>, bool)>(1);
    let (done, results) = mpsc::sync_channel(1);
    let helper = std::thread::spawn(move || {
        for (item, curves) in rx {
            done.send(item.helper(curves)).unwrap();
        }
    });
    for line in io::stdin().lock().lines() {
        let row = line.unwrap();
        let mut fields = row.split_whitespace();
        let mode = fields.next().unwrap();
        let hex = fields.next().unwrap();
        assert!(fields.next().is_none());
        let start = Instant::now();
        let cpu = unsafe { race_cpu_ns() };
        let width = 128 - u128::from_str_radix(hex, 16).unwrap().leading_zeros();
        let policy = match mode {
            "prior_switch" if width <= 112 => "old_race",
            "prior_switch" => "general2",
            "donor_switch" if width <= 96 => "old_race",
            "donor_switch" => "donate",
            "donate" | "donate_sieve" => mode,
            _ => panic!("unknown policy"),
        };
        let work = Arc::new(Job {
            n: CString::new(hex).unwrap(),
            winner: AtomicU8::new(0),
            mailbox: Mutex::new(Mailbox {
                slot: Slot::Empty,
                closed: false,
            }),
            changed: Condvar::new(),
            start,
        });
        let mut stats = [0u64; 8];
        let mut out = [0 as c_char; 80];
        let mut fallback = false;
        let answer = if policy == "general2" {
            assert_eq!(
                unsafe { race_general_workers(work.n.as_ptr(), out.as_mut_ptr(), 2) },
                1
            );
            work.verified(SIEVE, &out)
        } else {
            tx.send((Arc::clone(&work), policy != "donate_sieve"))
                .unwrap();
            let ok = unsafe {
                if policy == "old_race" {
                    race_qs(work.n.as_ptr(), out.as_mut_ptr(), stop, work.ctx())
                } else {
                    race_join_native(
                        work.n.as_ptr(),
                        out.as_mut_ptr(),
                        stop,
                        submit,
                        finish,
                        work.ctx(),
                        stats.as_mut_ptr(),
                    )
                }
            };
            let mut main_answer = match ok {
                1 => Some(work.verified(SIEVE, &out)),
                0 => None,
                code => panic!("sieve provider returned {code}"),
            };
            work.close();
            let aux = results.recv().unwrap();
            match work.winner.load(Ordering::Acquire) {
                CURVES => aux.unwrap(),
                SIEVE => main_answer.take().unwrap(),
                0 => {
                    fallback = true;
                    assert_eq!(
                        unsafe { race_general_workers(work.n.as_ptr(), out.as_mut_ptr(), 2) },
                        1
                    );
                    work.verified(SIEVE, &out)
                }
                _ => unreachable!(),
            }
        };
        let ns = start.elapsed().as_nanos();
        let cpu = unsafe { race_cpu_ns() } - cpu;
        print!(
            "{mode}\t{hex}\t{}\t{}\t{ns}\t{cpu}\t{}\t{}\t{}\t{policy}",
            answer.p,
            answer.q,
            answer.time,
            work.winner.load(Ordering::Relaxed),
            u8::from(fallback)
        );
        for value in stats {
            print!("\t{value}");
        }
        println!();
    }
    drop(tx);
    helper.join().unwrap();
}
