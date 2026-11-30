// Independent small-input EC prepass experiment. Zero preserves the native schedule.
#[no_mangle]
pub extern "C" fn prepass_curve_cap(bits: usize, strategy: u32) -> u32 {
    match (bits, strategy) {
        (96, 1) => 3,
        (112, 1) => 5,
        (128, 1) => 9,
        (96, 2) => 5,
        (112, 2) => 9,
        (128, 2) => 14,
        _ => 0,
    }
}
