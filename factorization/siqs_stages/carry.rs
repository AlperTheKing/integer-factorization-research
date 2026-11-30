//! Word products of the common residuals in one selected SIQS dependency.
#![no_std]

/// Skip fully smooth rows (encoded by zero). Return the next nonoverflowing
/// word, advancing the cursor. A factor that does not fit starts the next word.
#[no_mangle]
pub unsafe extern "C" fn carry_word(
    denominators: *const u32,
    rows: *const u32,
    count: u32,
    cursor: *mut u32,
) -> u64 {
    let mut position = *cursor;
    let mut product = 1u64;
    while position < count {
        let row = *rows.add(position as usize) as usize;
        let r = *denominators.add(row) as u64;
        if r > 1 {
            match product.checked_mul(r) {
                Some(value) => product = value,
                None => break,
            }
        }
        position += 1;
    }
    *cursor = position;
    product
}
