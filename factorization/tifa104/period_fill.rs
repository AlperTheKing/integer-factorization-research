//! Initialize an entire SIQS half from the period of its first active roots.
#![no_std]
use core::{ptr, slice};

// A packed scalar word permits volatile loads and stores at byte alignment.
// This keeps LLVM from replacing the tile loop with a vectorized runtime copy.
#[repr(C, packed)]
#[derive(Clone, Copy)]
struct Word(u64);

fn extend(scores: &mut [u8], mut written: usize) {
    while written < scores.len() {
        let span = written.min(scores.len() - written);
        let mut offset = 0;
        while offset + 8 <= span {
            unsafe {
                let source = scores.as_ptr().add(offset).cast::<Word>();
                let target = scores.as_mut_ptr().add(written + offset).cast::<Word>();
                ptr::write_volatile(target, ptr::read_volatile(source));
            }
            offset += 8;
        }
        for j in offset..span {
            // j < span <= written and written + span <= scores.len().
            unsafe {
                *scores.get_unchecked_mut(written + j) = *scores.get_unchecked(j);
            }
        }
        written += span;
    }
}

// All four prime-indexed slices are supplied at the same native length.
unsafe fn initialize(
    scores: &mut [u8],
    primes: &[u32],
    logs: &[u8],
    roots: (&[i32], &[i32]),
    first: usize,
    excluded: &[u32],
    threshold: u8,
    negative: bool,
) -> usize {
    let mut end = first;
    let mut period = 1usize;
    let mut skips = excluded.iter().copied().peekable();
    while let Some(&i) = skips.peek() {
        if i as usize >= first {
            break;
        }
        skips.next();
    }
    while end < primes.len() {
        if skips.peek().copied() == Some(end as u32) {
            skips.next();
            end += 1;
            continue;
        }
        let p = primes[end] as usize;
        // Demand at least four copies in a half. TIFA widths fit in u32.
        if p as u64 * period as u64 > scores.len() as u64 / 4 {
            break;
        }
        let next = period * p;
        if period == 1 {
            scores.get_unchecked_mut(..next).fill(threshold);
        } else {
            extend(scores.get_unchecked_mut(..next), period);
        }
        for r in [*roots.0.get_unchecked(end), *roots.1.get_unchecked(end)] {
            let r = r as usize;
            let start = if negative { p - 1 - r } else { r };
            let mut pos = start;
            while pos < next {
                let cell = scores.get_unchecked_mut(pos);
                *cell = cell.wrapping_sub(*logs.get_unchecked(end));
                pos += p;
            }
        }
        period = next;
        end += 1;
    }
    if period == 1 {
        scores.fill(threshold);
    } else {
        extend(scores, period);
    }
    end
}

/// Arrays come from the same single, unbucketed native context. The two signed
/// root arrays store positive-half residues; excluded entries may lack a root.
#[no_mangle]
pub unsafe extern "C" fn tifa_period_fill(
    scores: *mut u8,
    width: u32,
    primes: *const u32,
    logs: *const u8,
    r1: *const i32,
    r2: *const i32,
    count: u32,
    first: u32,
    excluded: *const u32,
    nex: u32,
    threshold: u8,
    negative: i32,
) -> u32 {
    let n = count as usize;
    let excluded = if nex == 0 {
        &[]
    } else {
        slice::from_raw_parts(excluded, nex as usize)
    };
    initialize(
        slice::from_raw_parts_mut(scores, width as usize),
        slice::from_raw_parts(primes, n),
        slice::from_raw_parts(logs, n),
        (slice::from_raw_parts(r1, n), slice::from_raw_parts(r2, n)),
        first as usize,
        excluded,
        threshold,
        negative != 0,
    ) as u32
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn signs_masks_equal_roots_and_partial_periods() {
        let primes = [2u32, 3, 5, 7, 11, 13, 17, 19, 23];
        let logs = [255, 251, 239, 1, 2, 17, 125, 127, 128];
        for mask in [0u16, 5, 7, 128, 509, 511] {
            let mut skip = [0u32; 9];
            let mut count = 0;
            for i in 0..9 {
                if mask >> i & 1 != 0 {
                    skip[count] = i;
                    count += 1;
                }
            }
            for offset in 0..16 {
                let r1 = primes.map(|p| (offset % p) as i32);
                let r2 = primes.map(|p| ((p - 1 - offset % p + offset / 4) % p) as i32);
                for width in [0, 1, 7, 8, 23, 24, 119, 120, 599, 600, 4101] {
                    for negative in [false, true] {
                        for first in [0, 2, 8, 9] {
                            let mut out = [47; 4102];
                            let end = unsafe {
                                initialize(
                                    &mut out[..width],
                                    &primes,
                                    &logs,
                                    (&r1, &r2),
                                    first,
                                    &skip[..count],
                                    18,
                                    negative,
                                )
                            };
                            for (i, &score) in out[..width].iter().enumerate() {
                                let x = if negative { -(i as i32) - 1 } else { i as i32 };
                                let mut value = 18u8;
                                for j in first..end {
                                    if mask >> j & 1 != 0 {
                                        continue;
                                    }
                                    let v = x.rem_euclid(primes[j] as i32);
                                    for r in [r1[j], r2[j]] {
                                        if v == r {
                                            value = value.wrapping_sub(logs[j]);
                                        }
                                    }
                                }
                                assert_eq!(score, value);
                            }
                            assert_eq!(out[width], 47);
                        }
                    }
                }
            }
        }
    }
}
