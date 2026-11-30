//! Recover original relation coefficients from the elimination history of a binary basis.
use std::slice;

// The native basis reserves floor(i / 64) + 1 words for the ith insertion.
fn offset(i: usize) -> usize {
    let group = i / 64;
    (32 * group + i % 64) * (group + 1)
}

fn expand(selected: &mut [u64], parents: &[u64], rank: usize) {
    let mut before = rank;
    while before != 0 {
        let word = (before - 1) / 64;
        let last = (before - 1) % 64;
        let pending = selected[word] & (u64::MAX >> (63 - last));
        if pending == 0 {
            before = word * 64;
            continue;
        }
        let pivot = word * 64 + 63 - pending.leading_zeros() as usize;
        let start = offset(pivot);
        let words = pivot.div_ceil(64);
        for (out, history) in selected[..words].iter_mut().zip(&parents[start..start + words]) {
            *out ^= history;
        }
        before = pivot;
    }
}

/// The two buffers belong to the native packed basis and never overlap. The
/// writable buffer covers ceil(rank / 64) words and the history covers offset(rank).
#[no_mangle]
pub unsafe extern "C" fn deferred_relations(selected: *mut u64, history: *const u64, rank: u32) {
    if rank == 0 {
        return;
    }
    let rank = rank as usize;
    let selected = unsafe { slice::from_raw_parts_mut(selected, rank.div_ceil(64)) };
    let history = unsafe { slice::from_raw_parts(history, offset(rank)) };
    expand(selected, history, rank);
}

#[cfg(test)]
mod tests {
    use super::*;

    // Build the eager representations in ascending order, then compare every
    // combination against expansion in reverse order.
    #[test]
    fn all_triangular_five_row_bases() {
        let rank = 5;
        for packed in 0..(1u64 << 10) {
            let mut history = vec![0; offset(rank)];
            let mut eager = [0; 5];
            for i in 0..rank {
                let shift = i * i.saturating_sub(1) / 2;
                let mask = (packed >> shift) & ((1 << i) - 1);
                history[offset(i)] = mask;
                let mut dependency = 1 << i;
                for (j, &prev) in eager[..i].iter().enumerate() {
                    if mask & (1 << j) != 0 {
                        dependency ^= prev;
                    }
                }
                eager[i] = dependency;
            }
            for selection in 0..(1 << rank) {
                let mut actual = [selection];
                expand(&mut actual, &history, rank);
                let expected = eager.iter().enumerate().filter(|(i, _)| selection & (1 << i) != 0)
                    .fold(0, |sum, (_, val)| sum ^ val);
                assert_eq!(actual[0], expected);
            }
        }
    }

    #[test]
    fn word_boundaries_and_multiple_paths_cancel() {
        for rank in [1usize, 63, 64, 65, 127, 128, 129, 401] {
            let words = rank.div_ceil(64);
            let mut history = vec![0; offset(rank)];
            let mut eager: Vec<Vec<u64>> = Vec::new();
            for i in 0..rank {
                let mut repr = vec![0; words];
                repr[i / 64] = 1 << (i % 64);
                for (j, prev) in eager.iter().enumerate() {
                    if (i * 31 + j * 7 + 19) % 17 < 5 {
                        history[offset(i) + j / 64] |= 1 << (j % 64);
                        for (a, b) in repr.iter_mut().zip(prev) { *a ^= b; }
                    }
                }
                eager.push(repr);
            }
            let mut selection = vec![0; words];
            let mut expected = vec![0; words];
            for (i, repr) in eager.iter().enumerate().filter(|(i, _)| i % 3 != 0) {
                selection[i / 64] |= 1 << (i % 64);
                for (a, b) in expected.iter_mut().zip(repr) { *a ^= b; }
            }
            expand(&mut selection, &history, rank);
            assert_eq!(selection, expected);
        }
        expand(&mut [], &[], 0);
    }
}
