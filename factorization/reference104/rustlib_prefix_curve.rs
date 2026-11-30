//! First Suyama-11 curve of Yamaquasi's upstream 65–160-bit automatic budget.
use yamaquasi::{arith::Num, ecm::ecm, Preferences, Uint, Verbosity};

#[no_mangle]
pub extern "C" fn yama_divisor(mode: u32, high: u64, low: u64) -> u64 {
    if mode != 1 {
        return 0;
    }
    let n = (Uint::from(high) << 64usize) + Uint::from(low);
    let mut prefs = Preferences::default();
    prefs.threads = Some(1);
    prefs.verbosity = Verbosity::Silent;
    if let Some(factors) = ecm(n, 1, 200, 7.7e3, &prefs, None) {
        for f in factors {
            if f.bits() >= 2 && f.bits() <= 64 && f < n {
                return f.low_u64();
            }
        }
    }
    0
}
