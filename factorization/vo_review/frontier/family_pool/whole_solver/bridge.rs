use std::collections::HashSet;
use std::sync::{Arc, Mutex};
use std::thread;
use yamaquasi::{factor, Algo, Preferences, Uint, Verbosity};

include!("fixtures.inc");

#[repr(C)]
pub struct Words {
    pub w: [u64; 4],
}

// The diagnostics count distinct Rayon pool slots reaching the published
// non-aborting family callback. Timed calls keep the default empty callback.
#[no_mangle]
pub extern "C" fn fixture_siqs(input: Words, workers: u32, audit: bool, distinct: &mut u32) -> Words {
    let zero = Words { w: [0; 4] };
    if !FIXTURES.contains(&input.w) || !matches!(workers, 1 | 2 | 4) {
        return zero;
    }
    let mut digits = [0; 16];
    digits[..4].copy_from_slice(&input.w);
    let n = Uint::from_digits(digits);
    let mut prefs = Preferences::default();
    prefs.threads = Some(workers as usize);
    prefs.verbosity = Verbosity::Silent;
    let evidence = audit.then(|| Arc::new(Mutex::new(HashSet::new())));
    if let Some(seen) = evidence.clone() {
        let caller = thread::current().id();
        prefs.should_abort = Some(Box::new(move || {
            if workers == 1 || thread::current().id() != caller {
                seen.lock().unwrap().insert(thread::current().id());
            }
            false
        }));
    }
    let Ok(Ok(pair)) = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| factor(n, Algo::Siqs, &prefs))) else { return zero };
    *distinct = evidence.as_ref().map_or(0, |s| s.lock().unwrap().len() as u32);
    if pair.len() != 2 || pair[0] == pair[1] || pair[0] * pair[1] != n {
        return zero;
    }
    let mut out = Words { w: [0; 4] };
    out.w.copy_from_slice(&pair[0].digits()[..4]);
    out
}
