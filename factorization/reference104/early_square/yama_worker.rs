// Inserted only in the independently built worker-audit library.
use std::sync::atomic::{AtomicUsize, Ordering};
static ENTERED: [AtomicUsize; 2] = [AtomicUsize::new(0), AtomicUsize::new(0)];
static ACTIVE: AtomicUsize = AtomicUsize::new(0);
static PEAK: AtomicUsize = AtomicUsize::new(0);
static BASE: AtomicUsize = AtomicUsize::new(0);
static OS_MAX: AtomicUsize = AtomicUsize::new(0);
extern "C" { fn yama_process_threads() -> i32; }
fn os_threads() -> usize {
    usize::try_from(unsafe { yama_process_threads() }).unwrap()
}

static CREATED: AtomicUsize = AtomicUsize::new(0);
static OWNER: std::sync::OnceLock<ThreadId> = std::sync::OnceLock::new();

pub(crate) fn reset_evidence() {
    assert_eq!(*OWNER.get_or_init(|| thread::current().id()), thread::current().id());
    assert_eq!(ACTIVE.load(Ordering::SeqCst), 0);
    for v in &ENTERED { v.store(0, Ordering::SeqCst); }
    let base=os_threads();
    BASE.store(base, Ordering::SeqCst);
    OS_MAX.store(base, Ordering::SeqCst);
    PEAK.store(0, Ordering::SeqCst);
}

pub(crate) struct Active;
impl Drop for Active {
    fn drop(&mut self) { ACTIVE.fetch_sub(1, Ordering::SeqCst); }
}

pub(crate) fn begin_family() -> Active {
    let is_child = *OWNER.get().unwrap() != thread::current().id();
    if is_child { assert_eq!(rayon::current_thread_index(), Some(1)); }
    let previous = ENTERED[usize::from(is_child)].fetch_add(1, Ordering::SeqCst);
    if previous < 4 { OS_MAX.fetch_max(os_threads(), Ordering::SeqCst); }
    let active = ACTIVE.fetch_add(1, Ordering::SeqCst) + 1;
    PEAK.fetch_max(active, Ordering::SeqCst);
    Active
}

pub(crate) fn report(cap: u32) {
    eprintln!("YAMA_THREADS {} {} {} {} {} {} {}", cap, ENTERED[0].load(Ordering::SeqCst),
        ENTERED[1].load(Ordering::SeqCst), PEAK.load(Ordering::SeqCst),
        CREATED.load(Ordering::SeqCst), BASE.load(Ordering::SeqCst), OS_MAX.load(Ordering::SeqCst));
}
