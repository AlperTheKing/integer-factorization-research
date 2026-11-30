//! Choose a candidate count for the end of scalar SIQS relation collection.
#![cfg_attr(not(test), no_std)]

#[no_mangle]
pub extern "C" fn tifa_tail_count(stock: u32, missing: u32, previous: u32, gained: u32) -> u32 {
    if !(1..=32).contains(&missing) || gained == 0 || previous == 0 {
        return stock;
    }
    // ceil(1.25 * missing / observed_yield). The active bound on missing
    // leaves the numerator below 2^40 even for the largest possible batch.
    let numerator = 5 * u64::from(missing) * u64::from(previous);
    let denominator = 4 * u64::from(gained);
    numerator.div_ceil(denominator).max(16).min(u64::from(stock)) as u32
}

#[cfg(test)]
mod tests {
    use super::tifa_tail_count as cap;

    #[test]
    fn stock_at_stop_low_yield_and_empty_batches() {
        for missing in [0, 33, u32::MAX] {
            assert_eq!(cap(256, missing, 128, 32), 256);
        }
        assert_eq!(cap(256, 8, 128, 0), 256);
        assert_eq!(cap(256, 32, 512, 1), 256);
        assert_eq!(cap(7, 2, 8, 8), 7);
    }

    #[test]
    fn rounding_and_bounds() {
        assert_eq!(cap(128, 1, 64, 32), 16);
        assert_eq!(cap(256, 7, 127, 28), 40);
        for stock in [16, 23, 42, 193, 256, 500] {
            for missing in 1..=32 {
                for (previous, gained) in [(100, 5), (512, 127), (u32::MAX, u32::MAX)] {
                    let next = cap(stock, missing, previous, gained);
                    assert!((16..=stock).contains(&next));
                }
            }
        }
    }
}
