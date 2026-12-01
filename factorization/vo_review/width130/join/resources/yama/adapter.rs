use yamaquasi::{factor, Algo, Preferences, Uint, Verbosity};

include!("fixtures.inc");

#[no_mangle]
pub extern "C" fn fixture_init() -> i32 {
    1
}

#[no_mangle]
pub extern "C" fn fixture_close() {}

#[no_mangle]
pub extern "C" fn fixture_call(index: u32, partial: i32, output: *mut [u64; 4]) -> i32 {
    if partial != 0 || output.is_null() {
        return -1;
    }
    let Some(words) = FIXTURES.get(index as usize) else {
        return -1;
    };
    let mut digits = [0_u64; 16];
    digits[..4].copy_from_slice(words);
    let n = Uint::from_digits(digits);
    let result = std::panic::catch_unwind(|| {
        let mut preferences = Preferences::default();
        preferences.threads = Some(1);
        preferences.verbosity = Verbosity::Silent;
        factor(n, Algo::Auto, &preferences)
    });
    let Ok(Ok(factors)) = result else {
        return -1;
    };
    if factors.is_empty() || factors.len() > 4 {
        return -1;
    }
    for (i, f) in factors.iter().enumerate() {
        if f <= &Uint::ONE || f >= &n {
            return -1;
        }
        // The benchmark caller owns four full factor slots. Here every f < n
        // and n is from the compiled 130-bit panel, so four limbs suffice.
        unsafe {
            (*output.add(i)).copy_from_slice(&f.digits()[..4]);
        }
    }
    factors.len() as i32
}
