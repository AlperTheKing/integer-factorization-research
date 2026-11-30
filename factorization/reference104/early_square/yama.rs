use crate::{factor_from_pool, Algo, Preferences, Uint, Verbosity};
use std::sync::Mutex;
use std::thread::{self, ThreadId};

static POOL: Mutex<Option<(ThreadId, rayon::ThreadPool)>> = Mutex::new(None);

fn solve(n: Uint, cap: u32) -> Option<Vec<Uint>> {
    let mut prefs = Preferences::default();
    prefs.threads = Some(cap as usize);
    prefs.verbosity = Verbosity::Silent;
    if cap == 1 {
        return factor_from_pool(n, Algo::Siqs, &prefs, None).ok();
    }
    if cap != 2 {
        return None;
    }
    let mut guard = POOL.lock().ok()?;
    if guard.is_none() {
        let pool = rayon::ThreadPoolBuilder::new()
            .num_threads(2)
            .use_current_thread()
            .build().ok()?;
        *guard = Some((thread::current().id(), pool));
    }
    let (owner, pool) = guard.as_ref()?;
    if *owner != thread::current().id() || pool.current_thread_index() != Some(0) {
        return None;
    }
    pool.install(|| factor_from_pool(n, Algo::Siqs, &prefs, Some(pool))).ok()
}

#[no_mangle]
pub extern "C" fn yama_factor(words: &[u64; 4], left: &mut [u64; 4],
                             right: &mut [u64; 4], cap: u32) -> i32 {
    let mut limbs = [0u64; 16];
    limbs[..4].copy_from_slice(words);
    let n = Uint::from_digits(limbs);
    let result = std::panic::catch_unwind(|| solve(n, cap));
    let Ok(Some(f)) = result else { return 0 };
    if f.len() != 2 || f[0] <= Uint::ONE || f[1] <= Uint::ONE ||
        f[0] == f[1] || f[0] * f[1] != n {
        return 0;
    }
    left.copy_from_slice(&f[0].digits()[..4]);
    right.copy_from_slice(&f[1].digits()[..4]);
    1
}
