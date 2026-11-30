//! Ordered exact small-prime and power-cofactor probes, then stock bounded Brent.
include!(env!("DISPATCH_LOADER"));

use std::ffi::c_ulong;

#[link(name = "gmp")]
unsafe extern "C" {
    fn __gmpz_init(value: *mut Mpz);
    fn __gmpz_clear(value: *mut Mpz);
    fn __gmpz_set(out: *mut Mpz, value: *const Mpz);
    fn __gmpz_swap(left: *mut Mpz, right: *mut Mpz);
    fn __gmpz_cmp(left: *const Mpz, right: *const Mpz) -> c_int;
    fn __gmpz_cmp_ui(value: *const Mpz, bound: c_ulong) -> c_int;
    fn __gmpz_gcd(out: *mut Mpz, left: *const Mpz, right: *const Mpz);
    fn __gmpz_divexact(out: *mut Mpz, numerator: *const Mpz, divisor: *const Mpz);
    fn __gmpz_divisible_p(n: *const Mpz, divisor: *const Mpz) -> c_int;
    fn __gmpz_remove(out: *mut Mpz, n: *const Mpz, factor: *const Mpz) -> c_ulong;
    fn __gmpz_root(out: *mut Mpz, n: *const Mpz, degree: c_ulong) -> c_int;
    fn __gmpz_primorial_ui(out: *mut Mpz, bound: c_ulong);
}

struct Primorial(Integer);

// Construction finishes before OnceLock publishes the GMP object. Every
// subsequent operation on its limbs takes it only as an immutable operand.
unsafe impl Sync for Primorial {}
unsafe impl Send for Primorial {}

static PRODUCT: OnceLock<Primorial> = OnceLock::new();
static COMPLETE: OnceLock<Option<Probe>> = OnceLock::new();
static WIDE: OnceLock<Option<Probe>> = OnceLock::new();

fn small_product() -> &'static Mpz {
    let p = PRODUCT.get_or_init(|| {
        let mut z = Integer::new();
        unsafe { __gmpz_primorial_ui(&mut z.0, 65_535); }
        Primorial(z)
    });
    &(p.0).0
}

fn complete() -> Option<Probe> {
    probe_function(&COMPLETE, "DISPATCH_COMPLETE_LIB", env!("DISPATCH_DEFAULT_COMPLETE"), 0)
}

fn wide() -> Option<Probe> {
    probe_function(&WIDE, "DISPATCH_WIDE_LIB", env!("DISPATCH_DEFAULT_WIDE"), 0)
}

// A companion DSO exposes each additional mode via the driver's first selector.
fn effective(requested: u32) -> Option<u32> {
    if cfg!(raw_only) {
        (requested == 0).then_some(3)
    } else if cfg!(residual_only) {
        (requested == 0).then_some(4)
    } else {
        (requested <= 4).then_some(requested)
    }
}

#[no_mangle]
pub extern "C" fn pp_hidden_init_mode(requested: u32) -> c_int {
    let Some(mode) = effective(requested) else { return -1 };
    if mode != 1 {
        small_product();
    }
    if (mode == 3 || complete().is_some()) && wide().is_some() { 1 } else { -1 }
}

/// Significant GMP limb bytes, excluding spare capacity and object metadata.
#[no_mangle]
pub extern "C" fn pp_dispatch_primorial_bytes() -> usize {
    PRODUCT.get().map_or(0, |p| (p.0).0.size as usize * size_of::<c_ulong>())
}

#[inline(always)]
unsafe fn repeated_residual<const TRACE: bool>(
    out: *mut Mpz, n: *const Mpz, d: &Mpz, stages: *mut c_int,
) -> c_int {
    let mut remainder = Integer::new();
    let m = __gmpz_remove(&mut remainder.0, n, d);
    if m < 2 { return -1; }
    const BOUND: c_ulong = (1 << 28) - 1;
    if __gmpz_cmp_ui(&remainder.0, 1) > 0 {
        if __gmpz_cmp_ui(&remainder.0, BOUND) <= 0 {
            // n / r = d^m by construction, so r already has an exact certificate.
            __gmpz_set(out, &remainder.0);
            return 1;
        }
        let Some(search) = complete() else { return -1 };
        let mut x = Integer::new();
        let code = search(&mut x.0, &remainder.0, 0);
        if TRACE { *stages.add(2) = code; }
        if code < 0 { return code; }
        if code == 1 && __gmpz_cmp_ui(&x.0, 1) > 0 && __gmpz_cmp_ui(&x.0, BOUND) <= 0
            && __gmpz_divisible_p(&remainder.0, &x.0) != 0 {
            let mut quotient = Integer::new();
            let mut root = Integer::new();
            __gmpz_divexact(&mut quotient.0, &remainder.0, &x.0);
            if __gmpz_root(&mut root.0, &quotient.0, m) != 0 {
                __gmpz_set(out, &x.0);
                return 1;
            }
        }
    }
    __gmpz_set(out, d);
    if TRACE { *stages.add(3) = 1; }
    1
}

#[inline(always)]
unsafe fn run<const TRACE: bool>(
    out: *mut Mpz, n: *const Mpz, mode: u32, stages: *mut c_int,
) -> c_int {
    let mut saved = None;
    if mode != 1 {
        let mut d = Integer::new();
        __gmpz_gcd(&mut d.0, n, small_product());
        let nontrivial = __gmpz_cmp_ui(&d.0, 1) > 0;
        let proper = nontrivial && __gmpz_cmp(&d.0, n) < 0;
        if TRACE { *stages = i32::from(proper); }
        if (mode == 0 || mode == 4) && nontrivial {
            // d is squarefree. Its repeated primes are precisely gcd(d,n/d).
            let mut singleton = Integer::new();
            __gmpz_divexact(&mut singleton.0, n, &d.0);
            __gmpz_gcd(&mut singleton.0, &d.0, &singleton.0);
            __gmpz_divexact(&mut singleton.0, &d.0, &singleton.0);
            let split = __gmpz_cmp_ui(&singleton.0, 1) > 0 && __gmpz_cmp(&singleton.0, n) < 0;
            if TRACE { *stages.add(1) = i32::from(split); }
            if split {
                __gmpz_set(out, &singleton.0);
                return 1;
            }
        }
        if proper {
            if mode == 4 {
                return repeated_residual::<TRACE>(out, n, &d.0, stages);
            }
            if mode == 2 || mode == 3 {
                __gmpz_set(out, &d.0);
                return 1;
            }
            saved = Some(d);
        }
    }
    if mode != 3 {
        let Some(search) = complete() else { return -1 };
        let code = search(out, n, 0);
        if TRACE { *stages.add(2) = code; }
        if code != 0 { return code; }
    }
    if let Some(d) = saved {
        __gmpz_set(out, &d.0);
        if TRACE { *stages.add(3) = 1; }
        return 1;
    }
    let Some(brent) = wide() else { return -1 };
    let code = brent(out, n, 0);
    if TRACE { *stages.add(4) = code; }
    code
}

unsafe fn dispatch<const TRACE: bool>(
    out: *mut Mpz, n: *const Mpz, requested: u32, stages: *mut c_int,
) -> c_int {
    if TRACE { stages.cast::<[c_int; 5]>().write([-2; 5]); }
    let Some(mode) = effective(requested) else { return -1 };
    if n.is_null() || out.is_null() || (*n).size <= 0 { return -1; }
    if std::ptr::eq(out, n) {
        let mut returned = Integer::new();
        let code = run::<TRACE>(&mut returned.0, n, mode, stages);
        if code == 1 { __gmpz_swap(out, &mut returned.0); }
        return code;
    }
    run::<TRACE>(out, n, mode, stages)
}

#[no_mangle]
pub unsafe extern "C" fn pp_hidden(out: *mut Mpz, n: *const Mpz, mode: u32) -> c_int {
    dispatch::<false>(out, n, mode, std::ptr::null_mut())
}

#[no_mangle]
pub unsafe extern "C" fn pp_dispatch_replay(
    out: *mut Mpz, n: *const Mpz, mode: u32, stages: *mut c_int,
) -> c_int {
    if stages.is_null() { return -1; }
    dispatch::<true>(out, n, mode, stages)
}
