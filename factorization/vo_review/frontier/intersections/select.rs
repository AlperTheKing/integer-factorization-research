use std::slice;

const LIMIT: usize = 10240;
const SMALL: usize = 24;
const HIGH: u64 = 0x8080_8080_8080_8080;
const LANES: u64 = 0x0101_0101_0101_0101;

#[derive(Clone, Copy, Default)]
#[repr(C)]
pub struct Root {
    p: u32,
    first: u32,
    second: u32,
    weight: u32,
    reciprocal: u32,
    index: u32,
}

// The captured domain satisfies x*(p-1)<2^32 for positions and CRT numerators.
fn residue(x: u32, root: Root) -> u32 {
    x - ((u64::from(x) * u64::from(root.reciprocal)) >> 32) as u32 * root.p
}

fn accepted(x: u32, score: u8, roots: &[Root]) -> bool {
    let mut value = score;
    for &root in roots {
        let r = residue(x, root);
        if r == root.first || r == root.second {
            value = value.wrapping_add(root.weight as u8);
        }
    }
    value & 128 != 0
}

fn select(sieve: &[u8], roots: &[Root], inverses: &[u32], out: &mut [u32]) -> usize {
    assert!(sieve.len() <= LIMIT && sieve.len() % 8 == 0 && roots.len() < SMALL);
    let width = sieve.len() as u32;
    let max_weight = roots.iter().map(|r| r.weight).max().unwrap_or(0);
    let sum: u32 = roots.iter().map(|r| r.weight).sum();
    let band = 128 - max_weight;
    let mut tags = [0u8; LIMIT];
    for (j, &right) in roots.iter().enumerate() {
        for &left in &roots[..j] {
            let inverse = inverses[left.index as usize * SMALL + right.index as usize];
            let step = left.p * right.p;
            for (i, a) in [left.first, left.second].into_iter().enumerate() {
                if i == 1 && a == left.first {
                    continue;
                }
                for (k, b) in [right.first, right.second].into_iter().enumerate() {
                    if k == 1 && b == right.first {
                        continue;
                    }
                    let mut pos = a + left.p * residue((b + right.p - a) * inverse, right);
                    while pos < width {
                        let base = u32::from(sieve[pos as usize]);
                        if base < band && base + sum >= 128 {
                            let certain =
                                base + left.weight + right.weight >= 128 && base + sum <= 255;
                            tags[pos as usize] |= 128 + u8::from(certain);
                        }
                        pos += step;
                    }
                }
            }
        }
    }
    let mut count = 0;
    let repeated = u64::from(max_weight) * LANES;
    for (block, scores) in sieve.chunks_exact(8).enumerate() {
        let start = block * 8;
        let word = u64::from_le_bytes(scores.try_into().unwrap());
        let marked = u64::from_le_bytes(tags[start..start + 8].try_into().unwrap());
        let mut candidates = (word | ((word & !HIGH) + repeated) | marked) & HIGH;
        while candidates != 0 {
            let pos = start + (candidates.trailing_zeros() as usize >> 3);
            candidates &= candidates - 1;
            let base = sieve[pos];
            let certain = tags[pos] & 1 != 0 || (base >= 128 && u32::from(base) + sum <= 255);
            if certain || accepted(pos as u32, base, roots) {
                if count == out.len() {
                    return count;
                }
                out[count] = pos as u32;
                count += 1;
            }
        }
    }
    count
}

#[no_mangle]
pub unsafe extern "C" fn select_intersections(
    sieve: *const u8,
    width: usize,
    roots: *const Root,
    count: usize,
    inverses: *const u32,
    out: *mut u32,
    cap: usize,
) -> usize {
    select(
        slice::from_raw_parts(sieve, width),
        slice::from_raw_parts(roots, count),
        slice::from_raw_parts(inverses, SMALL * SMALL),
        slice::from_raw_parts_mut(out, cap),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn matches_dense_for_wrap_cap_and_repeated_roots() {
        let mut inv = vec![0; SMALL * SMALL];
        let mut entries = Vec::new();
        for (i, p) in [3u32, 7, 11, 23, 41, 43, 59, 71].into_iter().enumerate() {
            entries.push(Root {
                p,
                first: 1,
                second: if i % 2 == 0 { 1 } else { p - 1 },
                index: i as u32,
                weight: (p as f64).log2().round() as u32,
                reciprocal: (1u64 << 32).div_ceil(p.into()) as u32,
            });
            for (j, r) in entries[..i].iter().enumerate() {
                inv[j * SMALL + i] = (1..p).find(|n| (r.p * n) % p == 1).unwrap();
            }
        }
        for seed in [0usize, 17, 63, 251] {
            let values: Vec<u8> = (0..10240)
                .map(|i| ((i * 17 + seed) >> (i % 3)) as u8)
                .collect();
            for depth in [0, 1, 2, entries.len()] {
                let roots = &entries[..depth];
                let dense: Vec<u32> = (0..values.len())
                    .filter(|i| {
                        let mut b = values[*i];
                        for r in roots {
                            let m = *i as u32 % r.p;
                            if m == r.first || m == r.second {
                                b = b.wrapping_add(r.weight as u8);
                            }
                        }
                        b >= 128
                    })
                    .map(|i| i as u32)
                    .collect();
                for cap in [0, 1, 200, 255, 10240] {
                    let mut out = vec![0; cap];
                    let n = select(&values, roots, &inv, &mut out);
                    assert_eq!(&out[..n], &dense[..dense.len().min(cap)]);
                }
            }
        }
    }
}
