//! Return one proper word-sized divisor from a fixed Yamaquasi p−1 budget.
use yamaquasi::{arith::Num, pollard_pm1::{pm1_auto, pm1_small}, Uint, Verbosity};

#[no_mangle]
pub extern "C" fn yama_divisor(mode: u32, high: u64, low: u64) -> u64 {
    let n = (Uint::from(high) << 64usize) + Uint::from(low);
    let divisor = |f: Uint| (f.bits() >= 2 && f.bits() <= 64 && f < n).then(|| f.low_u64());
    match mode {
        1 => match pm1_auto(&n, Verbosity::Silent) {
            Some((factors, last)) => factors.into_iter().chain([last]).find_map(divisor).unwrap_or(0),
            None => 0,
        },
        2 => {
            let budget = match n.bits() {
                72..=80 => 20,
                81..=96 => 24,
                97..=104 => 28,
                _ => return 0,
            };
            pm1_small(&n, budget).into_iter().find_map(divisor).unwrap_or(0)
        }
        _ => 0,
    }
}
