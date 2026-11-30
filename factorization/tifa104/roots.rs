//! A factor-base prime index counts 2 as index zero. Indices 1..=96 cover 3..=509.
#![no_std]

include!(env!("TIFA_ROOTS_GENERATED"));

#[no_mangle]
pub extern "C" fn tifa_rust_root(prime_index: u32, residue: u32) -> u32 {
    let Some(&offset) = OFFSETS.get(prime_index.wrapping_sub(1) as usize) else {
        return u32::MAX;
    };
    match ROOTS.get(usize::from(offset) + residue as usize) {
        Some(&r) if r != u16::MAX => u32::from(r),
        _ => u32::MAX,
    }
}
