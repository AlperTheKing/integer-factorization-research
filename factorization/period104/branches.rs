//! Score a bundle of odd primes from two cyclic shifts of one divisibility table.

use std::slice;

const MAX_PRIMES: usize = 8;

#[derive(Default, PartialEq, Eq)]
struct Bundle {
    primes: [u16; MAX_PRIMES],
    weights: [u8; MAX_PRIMES],
    count: usize,
    modulus: u32,
}

impl Bundle {
    fn select(fb: &[u16], logs: &[u8], start: usize, cap: u32) -> Self {
        let mut bundle = Self {
            modulus: 1,
            ..Self::default()
        };
        for i in start..logs.len() {
            let p = fb[2 * i];
            if bundle.count == MAX_PRIMES
                || p < 3
                || p % 2 == 0
                || p == u16::MAX
                || bundle.modulus > cap / u32::from(p)
            {
                break;
            }
            bundle.primes[bundle.count] = p;
            bundle.weights[bundle.count] = logs[i];
            bundle.count += 1;
            bundle.modulus *= u32::from(p);
        }
        bundle
    }
}

#[derive(Default)]
pub struct Period {
    bundle: Bundle,
    len: usize,
    crt: [u32; MAX_PRIMES],
    weight_sum: u16,
    table: Box<[u8]>,
}

fn inverse(x: u32, p: u32) -> Option<u32> {
    let (mut a, mut b) = (i64::from(p), i64::from(x % p));
    let (mut s, mut t) = (0_i64, 1_i64);
    while b != 0 {
        let q = a / b;
        (a, b) = (b, a % b);
        (s, t) = (t, s - q * t);
    }
    (a == 1).then(|| s.rem_euclid(i64::from(p)) as u32)
}

impl Period {
    fn build(bundle: Bundle, len: usize) -> Option<Self> {
        let modulus = bundle.modulus as usize;
        let size = modulus.checked_add(len)?;
        let mut crt = [0; MAX_PRIMES];
        for (i, coeff) in crt.iter_mut().take(bundle.count).enumerate() {
            let p = u32::from(bundle.primes[i]);
            let quotient = bundle.modulus / p;
            *coeff = quotient * inverse(quotient, p)?;
        }
        let mut table = Vec::<u8>::new();
        table.try_reserve_exact(size).ok()?;
        table.resize(size, 0);
        for i in 0..bundle.count {
            let p = usize::from(bundle.primes[i]);
            for slot in table[..modulus].iter_mut().step_by(p) {
                *slot = slot.wrapping_add(bundle.weights[i]);
            }
        }
        // Doubling the initialized prefix needs only logarithmically many copies.
        let mut filled = modulus;
        while filled < size {
            let take = filled.min(size - filled);
            table.copy_within(..take, filled);
            filled += take;
        }
        let weight_sum = bundle.weights.iter().map(|&w| u16::from(w)).sum();
        Some(Self {
            bundle,
            len,
            crt,
            weight_sum,
            table: table.into_boxed_slice(),
        })
    }

    fn paint(&self, scores: &mut [u8], roots: &[u16]) -> bool {
        let mut left = 0_u64;
        let mut right = 0_u64;
        let mut coincident_weight = 0_u16;
        for i in 0..self.bundle.count {
            let (a, b) = (roots[2 * i], roots[2 * i + 1]);
            if a >= self.bundle.primes[i] || b >= self.bundle.primes[i] {
                return false;
            }
            let coeff = u64::from(self.crt[i]);
            left += u64::from(a) * coeff;
            right += u64::from(b) * coeff;
            if a == b {
                coincident_weight += u16::from(self.bundle.weights[i]);
            }
        }
        let m = u64::from(self.bundle.modulus);
        let offset = |root: u64| {
            let residue = root % m;
            if residue == 0 {
                0
            } else {
                (m - residue) as usize
            }
        };
        let l = offset(left);
        let r = offset(right);
        let left = &self.table[l..l + scores.len()];
        let right = &self.table[r..r + scores.len()];
        if self.weight_sum + coincident_weight <= 255 {
            paint_bytes::<true>(scores, left, right);
        } else {
            paint_bytes::<false>(scores, left, right);
        }
        true
    }
}

// Every 7-bit sum stays within its byte. Restore the high input bits by XOR
// to obtain eight independent modulo-256 additions, including on big endian.
#[inline(always)]
fn add_bytes(x: u64, y: u64) -> u64 {
    const LOW: u64 = 0x7f7f_7f7f_7f7f_7f7f;
    ((x & LOW) + (y & LOW)) ^ ((x ^ y) & !LOW)
}

fn paint_bytes<const FITS: bool>(scores: &mut [u8], left: &[u8], right: &[u8]) {
    let mut i = 0;
    while scores.len() - i >= 8 {
        let word = |bytes: &[u8]| u64::from_ne_bytes(bytes[i..i + 8].try_into().unwrap());
        let a = word(left);
        let b = word(right);
        let contribution = if FITS {
            a.wrapping_add(b)
        } else {
            add_bytes(a, b)
        };
        let output = add_bytes(word(scores), contribution);
        scores[i..i + 8].copy_from_slice(&output.to_ne_bytes());
        i += 8;
    }
    for j in i..scores.len() {
        scores[j] = scores[j].wrapping_add(left[j]).wrapping_add(right[j]);
    }
}

#[unsafe(no_mangle)]
pub extern "C" fn pr_period_new() -> *mut Period {
    Box::into_raw(Box::new(Period::default()))
}

/// # Safety
/// The caller owns the handle returned by `pr_period_new`. A null handle is accepted.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn pr_period_free(ptr: *mut Period) {
    if !ptr.is_null() {
        drop(unsafe { Box::from_raw(ptr) });
    }
}

/// # Safety
/// The handle must be null or live and exclusively accessible.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn pr_period_reset(ptr: *mut Period) {
    if let Some(period) = unsafe { ptr.as_mut() } {
        *period = Period::default();
    }
}

/// Adds both ordinary root hits (modulo 256) and returns the first unhandled
/// factor-base index. The allocation, invalid-root and ineligible-group exits
/// leave the score buffer untouched.
///
/// # Safety
/// The caller provides exclusive access to the live handle and the `len`
/// score bytes. The read-only arrays contain respectively `2*count`,
/// `2*count` and `count` entries and do not overlap the mutable objects.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn pr_period_paint(
    ptr: *mut Period,
    sv: *mut u8,
    len: u32,
    fb: *const u16,
    fbs: *const u16,
    logs: *const u8,
    start: u32,
    count: u32,
    cap: u32,
) -> u32 {
    if ptr.is_null()
        || sv.is_null()
        || fb.is_null()
        || fbs.is_null()
        || logs.is_null()
        || len == 0
        || start >= count
        || count - start < 2
    {
        return start;
    }
    let n = count as usize;
    if n > isize::MAX as usize / (2 * size_of::<u16>()) || len as usize > isize::MAX as usize {
        return start;
    }
    let period = unsafe { &mut *ptr };
    let fb = unsafe { slice::from_raw_parts(fb, 2 * n) };
    let logs = unsafe { slice::from_raw_parts(logs, n) };
    let bundle = Bundle::select(fb, logs, start as usize, cap);
    if bundle.count < 2 {
        return start;
    }
    let end = start + bundle.count as u32;
    let len = len as usize;
    if period.len != len || period.bundle != bundle {
        let Some(new) = Period::build(bundle, len) else {
            return start;
        };
        *period = new;
    }
    let scores = unsafe { slice::from_raw_parts_mut(sv, len) };
    let roots = unsafe { slice::from_raw_parts(fbs, 2 * n) };
    if period.paint(scores, &roots[2 * start as usize..2 * end as usize]) {
        end
    } else {
        start
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    struct Handle(*mut Period);
    impl Drop for Handle {
        fn drop(&mut self) {
            unsafe { pr_period_free(self.0) }
        }
    }

    fn compare(
        handle: &Handle,
        primes: &[u16],
        roots: &[u16],
        weights: &[u8],
        len: usize,
        start: u32,
        cap: u32,
        expected_end: u32,
    ) {
        let fb: Vec<_> = primes.iter().flat_map(|&p| [p, 1234]).collect();
        assert_eq!(roots.len(), 2 * primes.len());
        let mut scores: Vec<_> = (0..len + 7)
            .map(|i| (i as u8).wrapping_mul(137).wrapping_add(251))
            .collect();
        let mut expected = scores.clone();
        let end = unsafe {
            pr_period_paint(
                handle.0,
                scores.as_mut_ptr().add(3),
                len as u32,
                fb.as_ptr(),
                roots.as_ptr(),
                weights.as_ptr(),
                start,
                weights.len() as u32,
                cap,
            )
        };
        assert_eq!(end, expected_end);
        for i in start as usize..end as usize {
            for &r in &roots[2 * i..2 * i + 2] {
                for x in (usize::from(r)..len).step_by(usize::from(primes[i])) {
                    expected[x + 3] = expected[x + 3].wrapping_add(weights[i]);
                }
            }
        }
        assert_eq!(scores, expected);
    }

    #[test]
    fn full_period_all_roots_and_orientations() {
        let h = Handle(pr_period_new());
        for a in 0..3 {
            for b in 0..3 {
                for c in 0..5 {
                    for d in 0..5 {
                        compare(&h, &[3, 5], &[a, b, c, d], &[89, 161], 256, 0, 15, 2);
                        compare(&h, &[3, 5], &[a, b, c, d], &[192, 223], 256, 0, 15, 2);
                    }
                }
            }
        }
    }

    #[test]
    fn cache_and_boundaries() {
        let h = Handle(pr_period_new());
        let p = [2, 3, 5, 7, 11];
        let w = [6, 11, 35, 201, 39];
        let r = [0, 1, 0, 1, 0, 3, 2, 5, 7, 0];
        for mask in 0..16 {
            let mut rr = r;
            for i in 0..4 {
                if mask & (1 << i) != 0 {
                    rr.swap(2 + 2 * i, 3 + 2 * i);
                }
            }
            for len in [0, 1, 6, 7, 8, 9, 15, 16, 17, 104, 105, 106, 521] {
                compare(&h, &p, &rr, &w, len, 1, 1155, if len > 0 { 5 } else { 1 });
            }
        }
        compare(&h, &p, &r, &w, 500, 1, 14, 1);
        compare(&h, &p, &r, &w, 500, 1, 15, 3);
        compare(&h, &p, &r, &[6, 210, 199, 4, 8], 500, 1, 15, 3);
        compare(&h, &p, &r, &w, 500, 1, 105, 4);
        compare(&h, &p, &r, &w, 500, 2, 105, 4);
        compare(&h, &p, &r, &w, 500, 0, 105, 0);
        compare(&h, &p, &r, &w, 500, 4, 1155, 4);
        compare(&h, &p, &r, &w, 500, 5, 1155, 5);
        compare(
            &h,
            &[3, 5, 5],
            &[1, 2, 3, 4, 0, 2],
            &[2, 3, 5],
            97,
            0,
            90,
            0,
        );
        compare(
            &h,
            &[3, 5, 7],
            &[3, 1, 4, 2, 6, 4],
            &[4, 5, 6],
            97,
            0,
            105,
            0,
        );
        compare(
            &h,
            &[3, 5, 7],
            &[0, 1, 4, 2, 6, 4],
            &[4, 5, 6],
            97,
            0,
            105,
            3,
        );
        unsafe { pr_period_reset(h.0) };
        assert_eq!(unsafe { &*h.0 }.table.len(), 0);
        compare(
            &h,
            &[3, 5, 7],
            &[0, 1, 4, 2, 6, 4],
            &[4, 5, 6],
            97,
            0,
            105,
            3,
        );
        compare(&h, &[], &[], &[], 22, 0, 15, 0);
        unsafe {
            pr_period_reset(std::ptr::null_mut());
            pr_period_free(std::ptr::null_mut());
        }
    }

    #[test]
    fn packed_lanes() {
        for a in 0u8..=255 {
            for b in 0u8..=255 {
                let x: [u8; 8] = std::array::from_fn(|i| a.wrapping_add((69 * i % 29) as u8));
                let y: [u8; 8] = std::array::from_fn(|i| b.wrapping_sub((37 * i % 17) as u8));
                let expected: [u8; 8] = std::array::from_fn(|i| x[i].wrapping_add(y[i]));
                assert_eq!(
                    add_bytes(u64::from_ne_bytes(x), u64::from_ne_bytes(y)).to_ne_bytes(),
                    expected
                );
            }
        }
    }
}
