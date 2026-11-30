#![no_std]
use core::ffi::{c_int,c_ulong,c_void};

unsafe extern "C" {
    fn __gmpz_cmp(a: *const c_void, b: *const c_void) -> c_int;
    fn __gmpz_cmp_ui(a: *const c_void, b: c_ulong) -> c_int;
    fn __gmpz_mul(z: *mut c_void,a: *const c_void,b: *const c_void);
}

// The C driver allocates and owns the GMP integers. Only genuine proper
// factors enter the partition; the caller also checks its final product.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn external_leaf_accumulate(product: *mut c_void,
                                                 value: *const c_void,
                                                 n: *const c_void) -> bool {
    unsafe {
        if __gmpz_cmp_ui(value,1)<=0 || __gmpz_cmp(value,n)>=0 {
            return false;
        }
        __gmpz_mul(product,product,value);
        __gmpz_cmp(product,n)<=0
    }
}
