// Group single-limb magnitudes from native GMP terms; reduction stays in TIFA.
use core::slice;

#[repr(C)]
pub struct GmpInteger {
    allocated: i32,
    size: i32,
    limbs: *const u64,
}
#[repr(C)]
#[derive(Clone, Copy, Default, Debug, PartialEq, Eq)]
pub struct Product {
    lo: u64,
    hi: u64,
}
#[repr(C)]
#[derive(Default)]
pub struct State {
    pending: u64,
    has_pending: u32,
    negative: u32,
}

#[cfg(target_pointer_width = "64")]
const _: () = {
    use core::mem::{align_of, offset_of, size_of};
    assert!(size_of::<GmpInteger>() == 16 && align_of::<GmpInteger>() == 8);
    assert!(offset_of!(GmpInteger, size) == 4 && offset_of!(GmpInteger, limbs) == 8);
    assert!(
        size_of::<Product>() == 16 && align_of::<Product>() == 8 && offset_of!(Product, hi) == 8
    );
    assert!(size_of::<State>() == 16 && align_of::<State>() == 8);
    assert!(offset_of!(State, has_pending) == 8 && offset_of!(State, negative) == 12);
};

// The caller supplies at most 128 validated indices, room for ceil(len/2)
// products and len wide row IDs, and a state initialized to zero on first use.
// Return counts: low half is products, high half is wide row IDs.
#[no_mangle]
pub unsafe extern "C" fn tifa_pack_x_terms(
    rows: *const GmpInteger,
    indices: *const u32,
    len: u32,
    out: *mut Product,
    wide_rows: *mut u32,
    state: *mut State,
) -> u32 {
    if len == 0 {
        return 0;
    }
    let ids = unsafe { slice::from_raw_parts(indices, len as usize) };
    let state = unsafe { &mut *state };
    let mut nprod = 0usize;
    let mut wide = 0usize;
    for &id in ids {
        let row = unsafe { &*rows.add(id as usize) };
        if row.size < -1 || row.size > 1 {
            unsafe {
                wide_rows.add(wide).write(id);
            }
            wide += 1;
        } else {
            let x = if row.size == 0 {
                0
            } else {
                unsafe { *row.limbs }
            };
            state.negative ^= u32::from(row.size < 0);
            if state.has_pending != 0 {
                let z = u128::from(state.pending) * u128::from(x);
                unsafe {
                    out.add(nprod).write(Product {
                        lo: z as u64,
                        hi: (z >> 64) as u64,
                    });
                }
                nprod += 1;
                state.has_pending = 0;
            } else {
                state.pending = x;
                state.has_pending = 1;
            }
        }
    }
    (nprod as u32) | ((wide as u32) << 16)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn chronology_sign_and_unsigned_boundary() {
        let m = u64::MAX;
        let words = [m, m, 91, 7];
        let empty = core::ptr::null();
        let rows = [
            GmpInteger {
                allocated: 1,
                size: -1,
                limbs: &words[0],
            },
            GmpInteger {
                allocated: 1,
                size: 1,
                limbs: &words[1],
            },
            GmpInteger {
                allocated: 2,
                size: -2,
                limbs: words.as_ptr(),
            },
            GmpInteger {
                allocated: 0,
                size: 0,
                limbs: empty,
            },
            GmpInteger {
                allocated: 1,
                size: -1,
                limbs: &words[3],
            },
        ];
        let mut s = State::default();
        let mut p = [Product::default(); 128];
        let mut w = [0; 128];
        let run = |ids: &[u32], s: &mut State, p: &mut [Product], w: &mut [u32]| unsafe {
            tifa_pack_x_terms(
                rows.as_ptr(),
                ids.as_ptr(),
                ids.len() as u32,
                p.as_mut_ptr(),
                w.as_mut_ptr(),
                s,
            )
        };
        assert_eq!(run(&[0, 2], &mut s, &mut p, &mut w), 1 << 16);
        assert_eq!(w[0], 2);
        assert_eq!(run(&[1, 3, 4], &mut s, &mut p, &mut w), 2);
        assert_eq!(
            p[0],
            Product {
                lo: 1,
                hi: u64::MAX - 1
            }
        );
        assert_eq!(p[1], Product { lo: 0, hi: 0 });
        assert_eq!((s.has_pending, s.negative), (0, 0));
    }
}
