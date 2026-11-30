#![no_std]

#[unsafe(no_mangle)]
pub extern "C" fn mainline_q9_width(bits: usize, enabled:bool)->bool {
    enabled && (198..=206).contains(&bits)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_eligible_cofactors() {
        for b in 0..=1024 {
            assert!(!mainline_q9_width(b,false));
            assert_eq!(mainline_q9_width(b,true),(198..207).contains(&b));
        }
    }
}
