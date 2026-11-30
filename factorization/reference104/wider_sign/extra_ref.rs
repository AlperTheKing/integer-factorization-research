use crate::{factor, Algo, Preferences, Uint, Verbosity};

// The C adapter owns three disjoint three-limb arrays for the duration of the call.
#[no_mangle]
pub extern "C" fn yama_wide(
    words: &[u64; 3],
    left: &mut [u64; 3],
    right: &mut [u64; 3],
    automatic: bool,
) -> i32 {
    let mut digits = [0u64; 16];
    digits[..3].copy_from_slice(words);
    let n = Uint::from_digits(digits);
    let mut prefs = Preferences::default();
    prefs.threads = Some(1);
    prefs.verbosity = Verbosity::Silent;
    let method = if automatic { Algo::Auto } else { Algo::Siqs };
    let Ok(pair) = factor(n, method, &prefs) else { return 0; };
    if pair.len() != 2 || pair[0] == pair[1] || pair[0] * pair[1] != n {
        return 0;
    }
    left.copy_from_slice(&pair[0].digits()[..3]);
    right.copy_from_slice(&pair[1].digits()[..3]);
    1
}
