// The progress score is usable rows per million actually scanned coordinates.
#[no_mangle]
pub extern "C" fn checkpoint_choose(mode: u8, gained: u32, positions: u64,
                                    threshold: f64, word: u64) -> i32 {
    let choose = match mode {
        b'A' => true,
        b'G' => positions != 0 && (1e6 * f64::from(gained)) / (positions as f64) <= threshold,
        b'R' => {
            // Fixed random, progress-independent comparator for the input panel.
            let mut z = word.wrapping_add(0xb0d6a773c9b24415);
            z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
            z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
            z ^= z >> 31;
            (z >> 11) as f64 * (1.0 / ((1_u64 << 53) as f64)) < threshold
        },
        _ => false,
    };
    i32::from(choose)
}
