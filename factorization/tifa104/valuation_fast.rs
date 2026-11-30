//! Dense, paired scalar construction of the 576-byte valuation threshold.
pub const PERIOD: usize = 64 * 9;
const BASE: u64 = 0x0101_0101_0101_0101;

fn local_parts(a: u32, b: u32, c: u32) -> ([u8; 64], [u8; 9], u32) {
    // The first and second forward differences of Q(2x) are 4(a+b), 8a.
    let mut value = c as u8;
    let mut delta = (4 * (a + b)) as u8;
    let dd = (8 * a) as u8;
    let mut total_two = 0;
    let two = std::array::from_fn(|_| {
        let v = value.trailing_zeros().saturating_sub(3) as u8;
        total_two += u32::from(v);
        value = value.wrapping_add(delta);
        delta = delta.wrapping_add(dd);
        v
    });
    let mut total_three = 0;
    let three = std::array::from_fn(|x| {
        let x = 2 * x as u32;
        let v = match ((a * x + 2 * b) * x + c) % 9 {
            0 => 3,
            3 | 6 => 2,
            _ => 0,
        };
        total_three += u32::from(v);
        v
    });
    let center = (total_two * 9 + total_three * 64 + 288) / 576;
    (two, three, center)
}

fn build(a: u32, b: u32, c: u32, threshold: u32) -> [u64; 72] {
    let (two, three, center) = local_parts(a, b, c);
    let level = threshold + center;
    if !(9..=126).contains(&level) {
        return std::array::from_fn(|w| u64::from_ne_bytes(std::array::from_fn(|j| {
            let i = 8 * w + j;
            (level as i32 - i32::from(two[i % 64]) - i32::from(three[i % 9]))
                .clamp(1, 126) as u8
        })));
    }
    // Every lane starts in [9,126], loses at most 5+3, and never borrows.
    let level_word = u64::from(level) * BASE;
    let base_words: [u64; 8] = std::array::from_fn(|i| {
        level_word - u64::from_ne_bytes(two[i*8..i*8+8].try_into().unwrap())
    });
    let three_words: [u64; 9] = std::array::from_fn(|w| {
        u64::from_ne_bytes(std::array::from_fn(|j| three[(8 * w + j) % 9]))
    });
    std::array::from_fn(|w| base_words[w % 8] - three_words[w % 9])
}

fn repeat(data: &mut [u8], period: &[u8; PERIOD]) {
    let first = data.len().min(PERIOD);
    data[..first].copy_from_slice(&period[..first]);
    let mut filled = first;
    while filled < data.len() {
        let count = filled.min(data.len() - filled);
        let (prefix, suffix) = data.split_at_mut(filled);
        suffix[..count].copy_from_slice(&prefix[..count]);
        filled += count;
    }
}

/// The C bridge supplies disjoint data and cache, at least width and PERIOD
/// bytes long, coefficients in 0..2304 and a native threshold below 128.
#[no_mangle]
pub unsafe extern "C" fn tifa_fast_valuation_build(
    data: *mut u8, width: u32, cache: *mut [u8; PERIOD], a: u32, b: u32, c: u32,
    threshold: u32, negative: u32,
) {
    let words = build(a, b, c, threshold);
    for (i, &word) in words.iter().rev().enumerate() {
        (*cache).as_mut_ptr().add(8 * i).cast::<u64>().write_unaligned(word.swap_bytes());
    }
    let positive = &*words.as_ptr().cast::<[u8; PERIOD]>();
    let source = if negative == 0 { positive } else { &*cache };
    repeat(std::slice::from_raw_parts_mut(data, width as usize), source);
}

/// cache is the negative period previously prepared in this sieve context.
#[no_mangle]
pub unsafe extern "C" fn tifa_fast_valuation_repeat(
    data: *mut u8, width: u32, cache: *const [u8; PERIOD],
) {
    repeat(std::slice::from_raw_parts_mut(data, width as usize), &*cache);
}

#[cfg(test)]
#[path = "valuation.rs"]
mod reference;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn direct_and_cached_halves_match_reference() {
        let mut random = 9_u32;
        for i in 0..6000 {
            let mut coefficient = || {
                random = random.wrapping_mul(1664525).wrapping_add(1013904223);
                random % 2304
            };
            let (a,b,c) = (coefficient(), coefficient(), coefficient());
            let threshold = [0,1,8,9,35,65,125,126,127][i%9];
            let width = [0,1,7,8,63,64,575,576,577,1401,4096][i%11];
            let mut expected = vec![0; width];
            let mut actual = vec![255; width];
            let mut cached = [0_u8; PERIOD];
            for side in 0..=1 {
                unsafe {
                    reference::tifa_valuation_init(expected.as_mut_ptr(), width as u32,
                        a,b,c,threshold,side,0);
                    if side == 1 {
                        tifa_fast_valuation_repeat(actual.as_mut_ptr(), width as u32, &cached);
                        assert_eq!(actual, expected);
                        actual.fill(255);
                    }
                    tifa_fast_valuation_build(actual.as_mut_ptr(), width as u32, &mut cached,
                        a,b,c,threshold,side);
                }
                assert_eq!(actual, expected);
            }
        }
    }
}
