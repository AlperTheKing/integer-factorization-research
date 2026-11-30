// One register per supported input width. Its low 16 bits hold the last
// 16 completed outcomes and the upper bits hold their population count.
const WINDOW_MASK: u32 = u16::MAX as u32;

#[no_mangle]
pub extern "C" fn record_balance(register: u32, equal_widths: bool) -> u32 {
    let leaving = (register >> 15) & 1;
    let entering = u32::from(equal_widths);
    let count = (register >> 16) + entering - leaving;
    (count << 16) | ((register << 1 | entering) & WINDOW_MASK)
}

#[no_mangle]
pub extern "C" fn choose_sieve(bits: usize, register: u32) -> bool {
    let threshold = match bits {
        96 => 13,
        112 => 14,
        128 => 15,
        _ => return false,
    };
    register >> 16 >= threshold
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn all_histories_and_both_possible_outcomes() {
        for mask in 0..=WINDOW_MASK {
            let register = mask | (mask.count_ones() << 16);
            for equal in [false, true] {
                let next = record_balance(register, equal);
                let low = (2 * mask + u32::from(equal)) & WINDOW_MASK;
                assert_eq!(next, low | (low.count_ones() << 16));
            }
            for (bits, required) in [(96, 13), (112, 14), (128, 15), (130, 17)] {
                assert_eq!(choose_sieve(bits, register), mask.count_ones() >= required);
            }
        }
    }
}
