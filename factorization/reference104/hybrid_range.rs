// Width-only dispatch. Thresholds are the lower endpoints of ascending bands.
#[no_mangle]
pub unsafe extern "C" fn range_route(
    bits: usize,
    starts: *const u32,
    choices: *const u8,
    count: usize,
) -> u8 {
    let starts = unsafe { std::slice::from_raw_parts(starts, count) };
    let choices = unsafe { std::slice::from_raw_parts(choices, count) };
    let right = starts.partition_point(|&start| start as usize <= bits);
    choices.get(right.saturating_sub(1)).copied().unwrap_or(0)
}
