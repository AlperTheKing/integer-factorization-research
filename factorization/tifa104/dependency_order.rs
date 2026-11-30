//! Compute the Jacobi label from the same exponents used by native extraction.
#![no_std]

fn label(exponent_mod_four: u8, symbol: i32) -> u8 {
    if symbol == 0 || exponent_mod_four & 1 != 0 {
        return 3;
    }
    1 + (((symbol < 0) as u8) ^ ((exponent_mod_four >> 1) & 1))
}

// The C caller passes the bounds of the same dense/sparse tables it already
// traverses for extraction. Return 1 for label zero, 2 for one, 3 if unavailable.
#[no_mangle]
pub unsafe extern "C" fn tifa_order_dense(exponents: *const u8, negative: *const u8,
                                             n: usize, symbol: i32) -> u8 {
    let mut acc = 0u8;
    for i in 0..n {
        acc = acc.wrapping_add(*exponents.add(i) & *negative.add(i));
    }
    label(acc, symbol)
}

#[no_mangle]
pub unsafe extern "C" fn tifa_order_sparse(entries: *const u32, negative: *const u8,
                                              n: usize, symbol: i32) -> u8 {
    let mut acc = 0u8;
    for i in 0..n {
        let packed = *entries.add(i);
        acc = acc.wrapping_add(packed as u8 & *negative.add((packed >> 8) as usize));
    }
    label(acc, symbol)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dense_and_sparse_match_exact_exponents() {
        for x in [0u8, 1, 2, 3, 4, 31, 127, 253, 254, 255] {
            for y in [0u8, 1, 4, 17, 249, 255] {
                for flags in 0..4 {
                    let neg = [if flags & 1 != 0 {255} else {0},
                               if flags & 2 != 0 {255} else {0}];
                    let row = [x,y];
                    let sparse = [u32::from(x),256+u32::from(y)];
                    let t = u32::from(x & neg[0])+u32::from(y & neg[1]);
                    for symbol in [-1,0,1] {
                        let expected = if symbol == 0 || t % 2 != 0 {3}
                            else {1 + (((symbol == -1) as u8) ^ ((t/2%2) as u8))};
                        unsafe {
                            assert_eq!(tifa_order_dense(row.as_ptr(),neg.as_ptr(),2,symbol),expected);
                            assert_eq!(tifa_order_sparse(sparse.as_ptr(),neg.as_ptr(),2,symbol),expected);
                        }
                    }
                }
            }
        }
    }
}
