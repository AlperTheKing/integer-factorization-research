//! Greedy 64-bit chunks of the ordered product of QS half-exponents.
use core::slice;

#[no_mangle]
pub unsafe extern "C" fn tifa_pack_half_exponents(
    bases: *const u32, exponents: *const u32, len: u32, output: *mut u64, capacity: u32,
) -> u32 {
    if len == 0 { return 0; }
    if bases.is_null() || exponents.is_null() || output.is_null() { return u32::MAX; }
    let bases = unsafe { slice::from_raw_parts(bases, len as usize) };
    let powers = unsafe { slice::from_raw_parts(exponents, len as usize) };
    let mut used = 0;
    let mut word = 1u64;
    for (&p, &e) in bases.iter().zip(powers) {
        let mut count = e / 2;
        if count == 0 { continue; }
        if p < 2 { return u32::MAX; }
        let prime = u64::from(p);
        while count != 0 {
            if let Some(product) = word.checked_mul(prime) {
                word = product;
            } else {
                if used >= capacity { return u32::MAX; }
                unsafe { output.add(used as usize).write(word) };
                used += 1;
                word = prime;
            }
            count -= 1;
        }
    }
    if word != 1 {
        if used >= capacity { return u32::MAX; }
        unsafe { output.add(used as usize).write(word) };
        used += 1;
    }
    used
}
