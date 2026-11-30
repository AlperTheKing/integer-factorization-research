// Return sorted repeated factors, each occupying eight little-endian u64 words.
// The upstream command-line interface accepts at most 512 bits.
use std::panic::catch_unwind;
use yamaquasi::{factor, Algo, Preferences, Uint, Verbosity};

#[no_mangle]
pub unsafe extern "C" fn yama_auto(words: *const [u64; 8], result: *mut [u64; 8], capacity: usize) -> i32 {
    if words.is_null() || result.is_null() || !(1..=512).contains(&capacity) { return -1; }
    let mut input = [0u64; 16];
    input[..8].copy_from_slice(&*words);
    let n = Uint::from_digits(input);
    if n <= Uint::ONE { return -1; }
    let attempt = catch_unwind(|| {
        let mut prefs = Preferences::default();
        prefs.threads = Some(1);
        prefs.verbosity = Verbosity::Silent;
        factor(n, Algo::Auto, &prefs)
    });
    let Ok(Ok(mut factors)) = attempt else { return 0; };
    if factors.is_empty() || factors.len()>capacity { return -1; }
    factors.sort_unstable();
    for (i, f) in factors.iter().enumerate() {
        if *f<=Uint::ONE || *f>n { return -1; }
        (*result.add(i)).copy_from_slice(&f.digits()[..8]);
    }
    factors.len() as i32
}
