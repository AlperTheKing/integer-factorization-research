//! Fixed interval [ceil(3H/8), ceil(7H/8)) of the original one-chunk SIQS half.
use std::mem::MaybeUninit;
use std::num::NonZeroU32;

extern "C" {
    fn tifa_rust_fill_single(
        bytes: *mut u8,
        width: u32,
        primes: *const u32,
        logs: *const u8,
        roots1: *const i32,
        roots2: *const i32,
        counts: *const u32,
        count: u32,
        first: u32,
        avoid: *const u32,
        navoid: u32,
    );
}

/// The caller provides arrays of count <= 256 elements with positive base primes.
#[no_mangle]
pub unsafe extern "C" fn tifa_crop_prepare(
    offsets: *mut u32,
    counts: *mut u32,
    primes: *const u32,
    count: u32,
    lo: u32,
    hi: u32,
) {
    for i in 0..count as usize {
        let p = NonZeroU32::new_unchecked(*primes.add(i));
        *offsets.add(i) = lo % p;
        *counts.add(i) = (hi - lo) / p;
    }
}

#[no_mangle]
pub unsafe extern "C" fn tifa_crop_fill(
    bytes: *mut u8,
    lo: u32,
    hi: u32,
    primes: *const u32,
    logs: *const u8,
    roots1: *const i32,
    roots2: *const i32,
    offsets: *const u32,
    counts: *const u32,
    count: u32,
    first: u32,
    avoid: *const u32,
    navoid: u32,
) {
    let mut x = MaybeUninit::<[i32; 256]>::uninit();
    let mut y = MaybeUninit::<[i32; 256]>::uninit();
    let xs = x.as_mut_ptr().cast::<i32>();
    let ys = y.as_mut_ptr().cast::<i32>();
    for i in first as usize..count as usize {
        let p = *primes.add(i) as i32;
        let shift = *offsets.add(i) as i32;
        let move_root = |r: i32| {
            let t = r.wrapping_sub(shift);
            if t < 0 {
                t.wrapping_add(p)
            } else {
                t
            }
        };
        *xs.add(i) = move_root(*roots1.add(i));
        *ys.add(i) = move_root(*roots2.add(i));
    }
    // The fill kernel uses the byte just past its logical window for misses.
    // That position is inside the full sieve here. Preserve its original value.
    let spill = bytes.add(hi as usize);
    let keep = *spill;
    tifa_rust_fill_single(
        bytes.add(lo as usize),
        hi - lo,
        primes,
        logs,
        xs,
        ys,
        counts,
        count,
        first,
        avoid,
        navoid,
    );
    *spill = keep;
}
