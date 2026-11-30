use core::ffi::c_ulong;
use core::slice;

/// Packs positive factors into the fewest consecutive non-overflowing words.
/// Zeros and ones retain their mathematical product as well.
#[no_mangle]
pub unsafe extern "C" fn tifa_pack_product_words(
    input: *const u32,
    n: usize,
    output: *mut c_ulong,
    capacity: usize,
) -> usize {
    if n == 0 {
        return 0;
    }
    if input.is_null() || output.is_null() {
        return usize::MAX;
    }
    let mut used = 0;
    let mut current: c_ulong = 1;
    for &value in unsafe { slice::from_raw_parts(input, n) } {
        let value = c_ulong::from(value);
        if let Some(product) = current.checked_mul(value) {
            current = product;
        } else {
            if used == capacity {
                return usize::MAX;
            }
            unsafe { output.add(used).write(current) };
            used += 1;
            current = value;
        }
    }
    if used == capacity {
        return usize::MAX;
    }
    unsafe { output.add(used).write(current) };
    used + 1
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_boundary_and_short_buffer() {
        let source = [u32::MAX; 5];
        let mut output = [0; 5];
        let len = unsafe {
            tifa_pack_product_words(source.as_ptr(), source.len(), output.as_mut_ptr(), output.len())
        };
        if c_ulong::BITS == 64 {
            let big = c_ulong::from(u32::MAX);
            assert_eq!(&output[..len], &[big * big, big * big, big]);
        } else {
            assert_eq!(len, 5);
        }
        assert_eq!(unsafe {
            tifa_pack_product_words(source.as_ptr(), source.len(), output.as_mut_ptr(), len - 1)
        }, usize::MAX);
    }
}
