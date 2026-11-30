//! Bounded, scalar group-order search. The C adapter owns the input and output GMP integers.
use std::ffi::{c_int, c_ulong};
use std::mem::MaybeUninit;

#[repr(C)]
pub struct Raw {
    alloc: c_int,
    size: c_int,
    data: *mut c_ulong,
}

extern "C" {
    fn __gmpz_init_set_ui(x: *mut Raw, n: c_ulong);
    fn __gmpz_clear(x: *mut Raw);
    fn __gmpz_set(x: *mut Raw, n: *const Raw);
    fn __gmpz_set_ui(x: *mut Raw, n: c_ulong);
    fn __gmpz_setbit(x: *mut Raw, bit: c_ulong);
    fn __gmpz_sizeinbase(x: *const Raw, base: c_int) -> usize;
    fn __gmpz_cmp(x: *const Raw, y: *const Raw) -> c_int;
    fn __gmpz_cmp_ui(x: *const Raw, n: c_ulong) -> c_int;
    fn __gmpz_tstbit(x: *const Raw, bit: c_ulong) -> c_int;
    fn __gmpz_sqrt(x: *mut Raw, n: *const Raw);
    fn __gmpz_add(x: *mut Raw, a: *const Raw, b: *const Raw);
    fn __gmpz_sub(x: *mut Raw, a: *const Raw, b: *const Raw);
    fn __gmpz_mul(x: *mut Raw, a: *const Raw, b: *const Raw);
    fn __gmpz_mod(x: *mut Raw, a: *const Raw, n: *const Raw);
    fn __gmpz_gcd(x: *mut Raw, a: *const Raw, b: *const Raw);
    fn __gmpz_invert(x: *mut Raw, a: *const Raw, n: *const Raw) -> c_int;
    fn __gmpz_powm(x: *mut Raw, a: *const Raw, e: *const Raw, n: *const Raw);
    fn __gmpz_lcm_ui(x: *mut Raw, a: *const Raw, n: c_ulong);
}

struct Z(Raw);
impl Z {
    fn word(n: c_ulong) -> Self {
        let mut raw = MaybeUninit::<Raw>::uninit();
        unsafe {
            __gmpz_init_set_ui(raw.as_mut_ptr(), n);
            Self(raw.assume_init())
        }
    }
    fn p(&self) -> *const Raw {
        &self.0
    }
    fn m(&mut self) -> *mut Raw {
        &mut self.0
    }
    fn reduce(&mut self, n: *const Raw) {
        let p = self.m();
        unsafe { __gmpz_mod(p, p, n) }
    }
    fn trace(g: &Z, n: *const Raw) -> Self {
        let mut t = Self::word(0);
        unsafe {
            assert_ne!(__gmpz_invert(t.m(), g.p(), n), 0);
            let out = t.m();
            __gmpz_add(out, out, g.p());
        }
        t.reduce(n);
        t
    }
}
impl Drop for Z {
    fn drop(&mut self) {
        unsafe { __gmpz_clear(self.m()) }
    }
}

pub struct Setup {
    exponent: Z,
}
#[no_mangle]
pub extern "C" fn stride_setup() -> *mut Setup {
    let mut e = Z::word(1);
    for i in 2..=256 {
        let out = e.m();
        unsafe {
            __gmpz_lcm_ui(out, out, i);
        }
    }
    Box::into_raw(Box::new(Setup { exponent: e }))
}
#[no_mangle]
pub unsafe extern "C" fn stride_clear(s: *mut Setup) {
    if !s.is_null() {
        drop(Box::from_raw(s));
    }
}

fn traces(t: &Z, n: *const Raw) -> Vec<Z> {
    let mut list = Vec::with_capacity(33);
    list.push(Z::word(2));
    let mut first = Z::word(0);
    unsafe {
        __gmpz_set(first.m(), t.p());
    }
    list.push(first);
    for j in 2..=32 {
        let mut next = Z::word(0);
        let out = next.m();
        unsafe {
            __gmpz_mul(out, t.p(), list[j - 1].p());
            __gmpz_sub(out, out, list[j - 2].p());
        }
        next.reduce(n);
        list.push(next);
    }
    list
}

// A proper product gcd is already sufficient. If every local prime component
// occurs in the product, recover proper gcds from its individual terms.
unsafe fn collision(
    a: &Z,
    babies: &[Z],
    n: *const Raw,
    factor: *mut Raw,
    diff: &mut Z,
    product: &mut Z,
) -> bool {
    let p = product.m();
    __gmpz_set_ui(p, 1);
    for (i, b) in babies.iter().enumerate() {
        __gmpz_sub(diff.m(), a.p(), b.p());
        __gmpz_mul(p, p, diff.p());
        if i % 4 == 3 {
            __gmpz_mod(p, p, n);
        }
    }
    __gmpz_gcd(factor, p, n);
    if __gmpz_cmp_ui(factor, 1) == 0 {
        return false;
    }
    if __gmpz_cmp(factor, n) < 0 {
        return true;
    }
    for b in babies {
        __gmpz_sub(diff.m(), a.p(), b.p());
        __gmpz_gcd(factor, diff.p(), n);
        if __gmpz_cmp_ui(factor, 1) > 0 && __gmpz_cmp(factor, n) < 0 {
            return true;
        }
    }
    false
}

#[no_mangle]
pub unsafe extern "C" fn stride_factor(
    ctx: *const Setup,
    n: *const Raw,
    mode: u32,
    out: *mut Raw,
) -> bool {
    if ctx.is_null() || n.is_null() || out.is_null() {
        return false;
    }
    if !(1..=3).contains(&mode) || __gmpz_cmp_ui(n, 3) <= 0 || __gmpz_tstbit(n, 0) == 0 {
        return false;
    }
    let b = __gmpz_sizeinbase(n, 2);
    let mut stride = Z::word(65);
    match mode {
        2 => {
            __gmpz_set(stride.m(), n);
        }
        3 => {
            __gmpz_set_ui(stride.m(), 0);
            __gmpz_setbit(stride.m(), (2 * b - 1) as c_ulong);
            let p = stride.m();
            __gmpz_sqrt(p, p);
            __gmpz_setbit(p, 0);
        }
        _ => {}
    };
    let mut g = Z::word(2);
    let p = g.m();
    __gmpz_powm(p, p, (*ctx).exponent.p(), n);
    if __gmpz_cmp_ui(p, 1) == 0 {
        return false;
    }
    let baby = traces(&Z::trace(&g, n), n);
    let mut diff = Z::word(0);
    let mut product = Z::word(1);
    if collision(&baby[0], &baby[1..], n, out, &mut diff, &mut product) {
        return true;
    }
    __gmpz_powm(p, p, stride.p(), n);
    let giant = traces(&Z::trace(&g, n), n);
    giant[1..]
        .iter()
        .any(|t| collision(t, &baby, n, out, &mut diff, &mut product))
}
