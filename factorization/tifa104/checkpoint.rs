//! Relation counts for a speculative SIQS dependency solve. The stock collector
//! resumes with its ordinary target when the early matrix cannot split N.
#[no_mangle]
pub extern "C" fn early_relation_count(columns: u32, extra: u32, percent: u32) -> u32 {
    (columns * percent).div_ceil(100) + extra
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checkpoints_precede_the_ordinary_target() {
        for columns in 95..=260 {
            for percent in [60, 72, 84] {
                let target = early_relation_count(columns, 8, percent);
                assert!((1..columns).contains(&target));
                assert!(target < columns + 8);
            }
        }
    }
}
