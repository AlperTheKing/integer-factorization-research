#![no_std]

#[no_mangle]
pub unsafe extern "C" fn early_mode_decode(s: *const u8, len: usize) -> i32 {
    if s.is_null() {
        return 0;
    }
    match unsafe { core::slice::from_raw_parts(s, len) } {
        b"stock" => 0,
        b"skip" => 1,
        b"pm1" => 2,
        b"ecm" => 3,
        _ => -1,
    }
}
