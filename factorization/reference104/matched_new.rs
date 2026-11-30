use num_bigint::BigUint;
use num_traits::ToPrimitive;

/// The C caller verifies primality, reconstruction, and the expected pair.
#[no_mangle]
pub unsafe extern "C" fn square_ruler_pair(
    hi: u64,
    lo: u64,
    p: *mut u64,
    q: *mut u64,
) -> i32 {
    let n = BigUint::from((u128::from(hi) << 64) | u128::from(lo));
    let factors = crate::siqs::factor_completely(&n);
    if let [a, b] = factors.as_slice() {
        if let (Some(first), Some(second)) = (a.to_u64(), b.to_u64()) {
            unsafe {
                p.write(first);
                q.write(second);
            }
            return 1;
        }
    }
    0
}
