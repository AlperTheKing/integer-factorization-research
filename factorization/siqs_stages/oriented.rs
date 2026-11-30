#![no_std]

use core::ffi::{c_ulong, c_void};

type Z = *mut c_void;
type Src = *const c_void;

unsafe extern "C" {
    fn __gmpz_fdiv_ui(a: Src, b: c_ulong) -> c_ulong;
    fn __gmpz_mul(dst: Z, a: Src, b: Src);
    fn __gmpz_add(dst: Z, a: Src, b: Src);
    fn __gmpz_sub(dst: Z, a: Src, b: Src);
    fn __gmpz_divexact_ui(dst: Z, a: Src, b: c_ulong);
}

fn is_unit(mut a: u32, mut b: u32) -> bool {
    while b != 0 {
        let remainder = a % b;
        a = b;
        b = remainder;
    }
    a == 1
}

// The caller supplies two SIQS numerators with squares equal to D modulo r.
// A zero return leaves dst untouched and requests the original TIFA code.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn oriented_pair(dst: Z, left: Src, right: Src, d: Src, r: u32) -> i32 {
    if !(2..=15_000_000).contains(&r) {
        return 0;
    }
    let modulus = c_ulong::from(r);
    let a = unsafe { __gmpz_fdiv_ui(left, modulus) } as u32;
    let b = unsafe { __gmpz_fdiv_ui(right, modulus) } as u32;
    let sign = if a == b {
        1
    } else if a + b == r {
        -1
    } else {
        return 0;
    };
    // A unit left root implies gcd(r,D)=1 and hence gcd(r,N)=1.
    // Possible nonunits retain the stock inversion success/failure decision.
    if !is_unit(a, r) {
        return 0;
    }
    unsafe {
        __gmpz_mul(dst, left, right);
        if sign > 0 {
            __gmpz_sub(dst, dst, d);
        } else {
            __gmpz_add(dst, dst, d);
        }
        __gmpz_divexact_ui(dst, dst, modulus);
    }
    sign
}
