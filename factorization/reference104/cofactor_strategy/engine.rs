// Resident scalar cofactor runner for odd distinct semiprimes up to 128 bits.
use std::collections::BTreeMap;
use std::ffi::{c_char, c_void, CStr, CString};
use std::io::{self, BufRead};
use std::ptr;
use std::sync::atomic::{AtomicU8, Ordering};
use std::sync::{mpsc, Arc};
use std::thread;
use std::time::Instant;

type Pair = (u128, u128);
type Stop = extern "C" fn(*mut c_void) -> i32;
type NativeProbe = unsafe extern "C" fn(*const c_char, *mut c_char, Stop, *mut c_void) -> i32;
#[link(name = "racenative")]
extern "C" {
    fn race_qs(n: *const c_char, f: *mut c_char, stop: Stop, ctx: *mut c_void) -> i32;
    fn race_ecm(n: *const c_char, f: *mut c_char, stop: Stop, ctx: *mut c_void) -> i32;
    fn race_qs_workers(n: *const c_char, f: *mut c_char, cap: u32) -> i32;
    fn race_general_workers(n: *const c_char, f: *mut c_char, cap: u32) -> i32;
    fn race_cpu_ns() -> u64;
}
extern "C" {
    fn solver_init(proof: i32, library: *const c_char, a4: *const c_char);
    fn solver_prepare(engine: u32, directory: *const c_char);
    fn solver_pair(engine: u32, cap: u32, hi: u64, lo: u64, p: *mut c_char, q: *mut c_char) -> i32;
    fn solver_prime(proof: i32, hi: u64, lo: u64) -> i32;
    fn engine_facul_init(path: *const c_char);
    fn engine_facul_open(hi: u64, lo: u64) -> *mut c_void;
    fn engine_facul_apply(
        ctx: *mut c_void,
        stage: *const c_char,
        hi: *mut u64,
        lo: *mut u64,
    ) -> i32;
    fn engine_facul_close(ctx: *mut c_void);
    fn engine_cross_init(path: *const c_char);
    fn engine_cross(stage: *const c_char, n: *const c_char, f: *mut c_char) -> i32;
}

struct Input {
    n: u128,
    text: CString,
    winner: AtomicU8,
}

impl Input {
    fn read(s: &str) -> Self {
        assert!(
            !s.is_empty() && s.len() <= 32 && s.bytes().all(|c| c.is_ascii_hexdigit()),
            "expected an unsigned hexadecimal integer of at most 128 bits"
        );
        let n = u128::from_str_radix(s, 16).unwrap();
        assert!(n >= 3 && n % 2 == 1, "expected an odd distinct semiprime");
        Self {
            n,
            text: CString::new(s).unwrap(),
            winner: AtomicU8::new(0),
        }
    }

    fn split(&self, p: u128) -> Pair {
        assert!(
            p > 1 && p < self.n && self.n % p == 0,
            "invalid divisor for {:x}",
            self.n
        );
        let q = self.n / p;
        (p.min(q), p.max(q))
    }
}

fn decode(out: &[c_char; 80]) -> u128 {
    assert!(out.contains(&0));
    let s = unsafe { CStr::from_ptr(out.as_ptr()) }.to_str().unwrap();
    u128::from_str_radix(s, 16).unwrap()
}

// A4's native bridge maps composite to false and prime or probable prime to true.
// A native error is fatal. Its pinned build uses prime-expected order at k=128.
fn a4_accepts(p: u128) -> bool {
    unsafe { solver_prime(6, (p >> 64) as u64, p as u64) == 1 }
}

fn verify(pair: Pair) {
    let smaller_accepted = a4_accepts(pair.0);
    let larger_accepted = a4_accepts(pair.1);
    assert!(
        pair.0 != pair.1 && smaller_accepted && larger_accepted,
        "expected two distinct prime factors, obtained {:x}, {:x}",
        pair.0,
        pair.1
    );
}

extern "C" fn cancelled(ctx: *mut c_void) -> i32 {
    let input = unsafe { &*ctx.cast::<Input>() };
    (input.winner.load(Ordering::Acquire) != 0) as i32
}

fn native_probe(input: &Input, search: NativeProbe) -> Option<Pair> {
    let mut out = [0; 80];
    let status = unsafe {
        search(
            input.text.as_ptr(),
            out.as_mut_ptr(),
            cancelled,
            ptr::from_ref(input).cast_mut().cast(),
        )
    };
    match status {
        0 => None,
        1 => Some(input.split(decode(&out))),
        status => panic!("native probe failed with {status} on {:x}", input.n),
    }
}

fn native_complete(input: &Input, general: bool, cap: u32) -> Option<Pair> {
    let mut out = [0; 80];
    let search = if general {
        race_general_workers
    } else {
        race_qs_workers
    };
    match unsafe { search(input.text.as_ptr(), out.as_mut_ptr(), cap) } {
        0 => None,
        1 => Some(input.split(decode(&out))),
        status => panic!("native solver failed with {status} on {:x}", input.n),
    }
}

fn reference(input: &Input, engine: u32, cap: u32) -> Pair {
    let mut p = [0; 80];
    let mut q = [0; 80];
    let ok = unsafe {
        solver_pair(
            engine,
            cap,
            (input.n >> 64) as u64,
            input.n as u64,
            p.as_mut_ptr(),
            q.as_mut_ptr(),
        )
    };
    assert_eq!(ok, 1, "reference failed for {:x}", input.n);
    let first = decode(&p);
    let second = decode(&q);
    let pair = input.split(first);
    assert_eq!(second, input.n / first);
    pair
}

#[derive(Clone, Copy, Eq, PartialEq)]
enum Family {
    Facul,
    Cross,
    Sieve,
    Tifa,
}
struct Stage {
    label: String,
    api_name: CString,
    family: Family,
}
impl Stage {
    fn new(label: &str) -> Self {
        let family = match label {
            "p1" | "pplus27" | "pplus65" | "ecm12a" | "ecm12b" | "ecm16" | "ecmsigma"
            | "default" => Family::Facul,
            "cross1" | "cross4" | "cross12" | "twin" | "solo65" => Family::Cross,
            "tifa_ec" => Family::Tifa,
            "sieve" => Family::Sieve,
            _ => panic!("unknown stage {label}"),
        };
        Self {
            label: label.into(),
            api_name: CString::new(label).unwrap(),
            family,
        }
    }
}

enum Schedule {
    All(Vec<Stage>),
    ByWidth(BTreeMap<u32, Vec<Stage>>),
}
impl Schedule {
    fn load(filename: &str) -> Self {
        let mut plans = BTreeMap::new();
        for line in std::fs::read_to_string(filename).unwrap().lines() {
            let line = line.split('#').next().unwrap().replace(',', " ");
            let mut fields = line.split_whitespace();
            let Some(width) = fields.next() else { continue };
            if width == "width" || width == "bits" {
                continue;
            }
            let width: u32 = width.parse().unwrap();
            assert!((1..=128).contains(&width));
            let names: Vec<_> = fields.collect();
            let stages = if names == ["-"] {
                vec![]
            } else {
                names.into_iter().map(Stage::new).collect()
            };
            assert!(
                plans.insert(width, stages).is_none(),
                "duplicate plan width {width}"
            );
        }
        assert!(!plans.is_empty(), "empty schedule file");
        Self::ByWidth(plans)
    }
    fn stages(&self, n: u128) -> &[Stage] {
        match self {
            Self::All(v) => v,
            Self::ByWidth(rows) => {
                let width = 128 - n.leading_zeros();
                rows.get(&width)
                    .unwrap_or_else(|| panic!("no plan for {width}-bit input"))
            }
        }
    }
    fn uses(&self, family: Family) -> bool {
        let has = |v: &Vec<Stage>| v.iter().any(|s| s.family == family);
        match self {
            Self::All(v) => has(v),
            Self::ByWidth(rows) => rows.values().any(has),
        }
    }
}

#[derive(Default)]
struct FaculContext(*mut c_void);
impl Drop for FaculContext {
    fn drop(&mut self) {
        if !self.0.is_null() {
            unsafe { engine_facul_close(self.0) };
        }
    }
}

fn stage(input: &Input, s: &Stage, ctx: &mut FaculContext) -> Option<Pair> {
    let (status, factor) = match s.family {
        Family::Sieve => return native_complete(input, false, 1),
        Family::Tifa => return native_probe(input, race_ecm),
        Family::Facul => {
            if ctx.0.is_null() {
                ctx.0 = unsafe { engine_facul_open((input.n >> 64) as u64, input.n as u64) };
                assert!(!ctx.0.is_null(), "CADO failed to create input context");
            }
            let (mut hi, mut lo) = (0, 0);
            let status =
                unsafe { engine_facul_apply(ctx.0, s.api_name.as_ptr(), &mut hi, &mut lo) };
            (status, u128::from(hi) << 64 | u128::from(lo))
        }
        Family::Cross => {
            let mut out = [0; 80];
            let status =
                unsafe { engine_cross(s.api_name.as_ptr(), input.text.as_ptr(), out.as_mut_ptr()) };
            (status, if status == 1 { decode(&out) } else { 0 })
        }
    };
    match status {
        0 => None,
        1 => Some(input.split(factor)),
        other => panic!("stage {} failed with {other} on {:x}", s.label, input.n),
    }
}

fn first_hit(input: &Input, stages: &[Stage]) -> Option<(Pair, usize)> {
    let mut ctx = FaculContext::default();
    for (index, s) in stages.iter().enumerate() {
        if input.winner.load(Ordering::Acquire) != 0 {
            break;
        }
        if let Some(pair) = stage(input, s, &mut ctx) {
            return Some((pair, index));
        }
    }
    None
}

type WorkerResult = Option<(Pair, usize)>;
struct Worker {
    submit: mpsc::Sender<Arc<Input>>,
    result: mpsc::Receiver<WorkerResult>,
    handle: thread::JoinHandle<()>,
}

impl Worker {
    fn start(plan: Arc<Schedule>) -> Self {
        let (submit, jobs) = mpsc::channel::<Arc<Input>>();
        let (finished, result) = mpsc::channel();
        let (ready, wait) = mpsc::sync_channel(0);
        let handle = thread::spawn(move || {
            ready.send(()).unwrap();
            for job in jobs {
                let hit = first_hit(&job, plan.stages(job.n));
                if hit.is_some() {
                    let _ = job
                        .winner
                        .compare_exchange(0, 2, Ordering::AcqRel, Ordering::Acquire);
                }
                finished.send(hit).unwrap();
            }
        });
        wait.recv().unwrap();
        Self {
            submit,
            result,
            handle,
        }
    }
    fn finish(self) {
        drop(self.submit);
        self.handle.join().unwrap();
    }
}

type ResultRow<'a> = (Option<Pair>, &'a str, bool);
fn fallback(input: &Input, cap: u32) -> ResultRow<'static> {
    if let Some(pair) = native_complete(input, false, cap) {
        return (Some(pair), "sieve", false);
    }
    let pair = native_complete(input, true, cap).expect("general rescue failed");
    (Some(pair), "general_rescue", false)
}

fn race<'a>(input: &Arc<Input>, worker: &Worker, stages: &'a [Stage]) -> ResultRow<'a> {
    if stages.is_empty() {
        return fallback(input, 1);
    }
    worker.submit.send(input.clone()).unwrap();
    let sieve = native_probe(input, race_qs);
    if sieve.is_some() {
        let _ = input
            .winner
            .compare_exchange(0, 1, Ordering::AcqRel, Ordering::Acquire);
    }
    let prefix = worker.result.recv().unwrap();
    match input.winner.load(Ordering::Acquire) {
        1 => (Some(sieve.unwrap()), "sieve", false),
        2 => {
            let (pair, i) = prefix.unwrap();
            (Some(pair), &stages[i].label, true)
        }
        0 => (
            Some(native_complete(input, true, 1).expect("general rescue failed")),
            "general_rescue",
            false,
        ),
        _ => unreachable!(),
    }
}

fn control(mode: &str) -> Option<(u32, u32)> {
    match mode {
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

fn setting(var: &str, default: &str) -> CString {
    CString::new(std::env::var(var).unwrap_or_else(|_| default.to_owned())).unwrap()
}

fn main() {
    const HELP: &str = "runner MODE [STAGE|FILE]\nModes: probe STAGE, single STAGE, sequence FILE, parallel FILE, cado, sieve, sieve2, stock1, stock2, retained1, retained2, msiqs1, flint1, parifactor1, race, switch.\nStages: p1, pplus27, pplus65, ecm12a, ecm12b, ecm16, ecmsigma, default, tifa_ec, cross1, cross4, cross12, twin, solo65, sieve.\nstdin: hexadecimal odd distinct semiprimes, 72 to 128 bits, one per line. stdout: mode n p q wall_ns cpu_ns winner hit; integers n,p,q in hex. probe returns zero factors on miss.\nFILE: one row per bit width: width [stages ...].";
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args.is_empty() || args == ["--help"] {
        println!("{HELP}");
        return;
    }
    let mode = args[0].as_str();
    let plan = match (mode, args.len()) {
        ("probe" | "single", 2) => Schedule::All(vec![Stage::new(&args[1])]),
        ("sequence" | "parallel", 2) => Schedule::load(&args[1]),
        ("cado", 1) => Schedule::All(vec![Stage::new("default")]),
        ("race" | "switch", 1) => Schedule::All(vec![Stage::new("tifa_ec")]),
        ("sieve" | "sieve2", 1) => Schedule::All(vec![]),
        (name, 1) if control(name).is_some() => Schedule::All(vec![]),
        _ => panic!("{HELP}"),
    };
    let plan = Arc::new(plan);
    if mode != "probe" {
        let path = setting("A4PAIR_LIB", "/private/tmp/pairproof-a4-01/liba4pair.dylib");
        unsafe { solver_init(6, c"".as_ptr(), path.as_ptr()) };
    }
    let provider = control(mode);
    if let Some((engine, _)) = provider {
        let dir = setting("PAIRPROOF_REFERENCES", "/private/tmp/parallel-ref-01");
        unsafe { solver_prepare(engine, dir.as_ptr()) };
    }
    if plan.uses(Family::Facul) {
        let path = setting(
            "FACUL_LIB",
            "/private/tmp/cofactor-facul-01/libfaculbench.dylib",
        );
        unsafe { engine_facul_init(path.as_ptr()) };
    }
    if plan.uses(Family::Cross) {
        let path = setting("CROSS_LIB", "/private/tmp/cofactor-cross-01/libcross.dylib");
        unsafe { engine_cross_init(path.as_ptr()) };
    }
    let worker =
        matches!(mode, "parallel" | "race" | "switch").then(|| Worker::start(plan.clone()));

    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let hex = line.trim();
        if hex.is_empty() {
            continue;
        }
        let cpu = unsafe { race_cpu_ns() };
        let start = Instant::now();
        let input = Arc::new(Input::read(hex));
        let stages = plan.stages(input.n);
        let (pair, winner, hit) = match mode {
            "probe" => match first_hit(&input, stages) {
                Some((p, i)) => (Some(p), stages[i].label.as_str(), true),
                None => (None, "miss", false),
            },
            "single" | "sequence" | "cado" => match first_hit(&input, stages) {
                Some((p, i)) => (Some(p), stages[i].label.as_str(), true),
                None => fallback(&input, 1),
            },
            "sieve" => fallback(&input, 1),
            "sieve2" => fallback(&input, 2),
            "switch" if input.n.ilog2() + 1 > 112 => (
                Some(native_complete(&input, true, 2).expect("general solver failed")),
                "general",
                false,
            ),
            "race" | "switch" | "parallel" => race(&input, worker.as_ref().unwrap(), stages),
            _ => {
                let (engine, cap) = provider.unwrap();
                (Some(reference(&input, engine, cap)), mode, false)
            }
        };
        if mode != "probe" {
            verify(pair.unwrap());
        }
        let elapsed = start.elapsed().as_nanos();
        let used = unsafe { race_cpu_ns() } - cpu;
        let (p, q) = pair.unwrap_or((0, 0));
        println!(
            "{mode} {:x} {p:x} {q:x} {elapsed} {used} {winner} {}",
            input.n,
            u8::from(hit)
        );
    }
    if let Some(worker) = worker {
        worker.finish();
    }
}
