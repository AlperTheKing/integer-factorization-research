//! Compress the exterior parity constraints of a bounded multiset of rough words.
use std::collections::{HashMap, HashSet};
use std::slice;

extern "C" {
    fn cofactor_batch_gcd(words: *const u64, overlaps: *mut u64, n: usize) -> i32;
    fn theory_last_overlaps(words: *const u64, n: usize, anchors: usize,
                           overlaps: *mut u64, split: *mut u64, probes: *mut u64) -> i32;
}

#[derive(Clone, Copy, Default)]
struct Group {
    count: u64,
    edge: (u64, u64),
    kind: u8,
}

// Every prime divisor is > p. Only repeated words completely private in the
// current pool require distinguishing an ineligible prime from a product.
fn private_composite(r: u64, p: u64, tests: &mut u64) -> bool {
    let bound = r.isqrt();
    let mut d = (p + 1) | 1;
    while d <= bound {
        *tests += 1;
        if r % d == 0 { return true; }
        d += 2;
    }
    false
}

#[no_mangle]
pub unsafe extern "C" fn theory_peel(
    rest: *const u64, n: usize, p: u64, l: u64, limit: u64, passes: u32,
    lp1: *mut u64, lp2: *mut u64, kind: *mut u8, stats: *mut u64,
) -> i32 {
    if rest.is_null() || lp1.is_null() || lp2.is_null() || kind.is_null() || stats.is_null()
        || n > isize::MAX as usize / 8 || !(1..=4).contains(&passes) || p < 2 || l <= p
        || u128::from(l) >= u128::from(p) * u128::from(p)
        || limit < l || u128::from(limit) > u128::from(l) * u128::from(p) {
        return 0;
    }
    let s = slice::from_raw_parts_mut(stats, 32);
    s.fill(0);
    s[0] = n as u64;
    let raw = slice::from_raw_parts(rest, n);
    let a = slice::from_raw_parts_mut(lp1, n);
    let b = slice::from_raw_parts_mut(lp2, n);
    let k = slice::from_raw_parts_mut(kind, n);
    a.fill(0);
    b.fill(0);
    k.fill(0);
    let p2 = u128::from(p) * u128::from(p);
    let mut anchors = HashSet::new();
    let mut groups = HashMap::<u64, Group>::new();
    for (i, &r) in raw.iter().enumerate() {
        let edge = if r == 1 {
            s[14] += 1;
            (1, 1)
        } else if r > p && r <= l {
            anchors.insert(r);
            s[15] += 1;
            (1, r)
        } else if u128::from(r) > p2 && r <= limit {
            let q = r.isqrt();
            if q*q != r {
                s[2] += 1;
                groups.entry(r).or_default().count += 1;
                continue;
            }
            s[4] += 1;
            (q, q)
        } else {
            continue;
        };
        k[i] = 1;
        (a[i], b[i]) = edge;
    }
    let mut anchor_words: Vec<_> = anchors.into_iter().collect();
    let mut active: Vec<_> = groups.keys().copied().collect();
    // Uniform iteration order across processes, independent of HashMap seeds.
    anchor_words.sort_unstable();
    active.sort_unstable();
    s[1] = anchor_words.len() as u64;
    s[3] = active.len() as u64;
    for pass in 0..passes as usize {
        if active.is_empty() { break; }
        s[16+pass] = active.len() as u64;
        let mut words = Vec::with_capacity(anchor_words.len() + active.len());
        words.extend_from_slice(&anchor_words);
        words.extend_from_slice(&active);
        let mut overlaps = vec![0; words.len()];
        let mut split = Vec::new();
        let final_pass = pass+1 == passes as usize;
        if final_pass {
            split.resize(words.len(), 0);
            let mut probes = 0;
            if theory_last_overlaps(words.as_ptr(), words.len(), anchor_words.len(),
                                    overlaps.as_mut_ptr(), split.as_mut_ptr(), &mut probes) != 1 {
                return 0;
            }
            s[11] += probes;
        } else if cofactor_batch_gcd(words.as_ptr(), overlaps.as_mut_ptr(), words.len()) != 0 {
            return 0;
        }
        let mut next = Vec::new();
        for (j, &r) in active.iter().enumerate() {
            let i = j + anchor_words.len();
            let g = overlaps[i];
            let entry = groups.get_mut(&r).unwrap();
            if g == r {
                s[20+pass] += 1;
                if !final_pass {
                    next.push(r);
                    continue;
                }
                let x = split[i];
                if x <= p || x > l || r % x != 0 { return 0; }
                let y = r / x;
                if y <= p || y > l || x == y { return 0; }
                entry.edge = (x.min(y), x.max(y));
                entry.kind = 1;
                s[10] += 1;
                s[13] += entry.count;
            } else if g == 0 || r % g != 0 {
                return 0;
            } else {
                s[24+pass] += 1;
                if entry.count == 1 {
                    s[5] += 1;
                    continue;
                }
                if g == 1 {
                    s[8] += 1;
                    if !private_composite(r, p, &mut s[9]) {
                        s[6] += 1;
                        continue;
                    }
                }
                entry.edge = (1, r);
                entry.kind = 2;
                s[7] += 1;
                s[12] += entry.count;
            }
        }
        active = next;
    }
    for (i, &r) in raw.iter().enumerate() {
        if k[i] == 0 && u128::from(r) > p2 && r <= limit {
            if let Some(entry) = groups.get(&r) {
                k[i] = entry.kind;
                (a[i], b[i]) = entry.edge;
            }
        }
    }
    1
}
