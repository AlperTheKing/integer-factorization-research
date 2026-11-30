// Compiled after the same pinned dlopen resolver and GMP integer wrapper as the dispatcher.
use std::ffi::c_ulong;

#[link(name = "gmp")]
unsafe extern "C" {
    fn __gmpz_primorial_ui(r: *mut Mpz, bound: c_ulong);
    fn __gmpz_gcd(r: *mut Mpz, a: *const Mpz, b: *const Mpz);
    fn __gmpz_divexact(r: *mut Mpz, a: *const Mpz, b: *const Mpz);
    fn __gmpz_mul(r: *mut Mpz, a: *const Mpz, b: *const Mpz);
    fn __gmpz_remove(r: *mut Mpz, a: *const Mpz, d: *const Mpz) -> c_ulong;
    fn __gmpz_root(r: *mut Mpz, a: *const Mpz, e: c_ulong) -> c_int;
}

const BOUND: c_ulong = (1 << 28) - 1;
static WIDE: OnceLock<Option<Probe>> = OnceLock::new();

// Only shared read operations on P occur after OnceLock has published it.
struct Product(Integer);
unsafe impl Send for Product {}
unsafe impl Sync for Product {}
static PRODUCT: OnceLock<Product> = OnceLock::new();

fn product() -> &'static Mpz {
    &PRODUCT.get_or_init(|| {
        let mut p = Integer::new();
        unsafe { __gmpz_primorial_ui(&mut p.0, 65535); }
        Product(p)
    }).0.0
}

fn wide() -> Option<Probe> {
    probe_function(&WIDE, "DISPATCH_WIDE_LIB", env!("CONTROL_WIDE"), 0)
}

#[no_mangle]
pub extern "C" fn pp_hidden_init_mode(mode: u32) -> c_int {
    if mode > 1 || wide().is_none() { return -1; }
    product();
    1
}

unsafe fn saturate(u: &mut Mpz, r: &mut Mpz, h: &mut Mpz) {
    loop {
        __gmpz_gcd(h, u, r);
        if __gmpz_cmp_ui(h, 1) == 0 { return; }
        __gmpz_mul(u, u, h);
        __gmpz_divexact(r, r, h);
    }
}

unsafe fn certifies(c: *const Mpz, r: *const Mpz, m: c_ulong) -> bool {
    if __gmpz_cmp_ui(c, 1) <= 0 || __gmpz_cmp_ui(c, BOUND) > 0 ||
       __gmpz_divisible_p(r, c) == 0 { return false; }
    let mut quotient = Integer::new();
    let mut root = Integer::new();
    __gmpz_divexact(&mut quotient.0, r, c);
    __gmpz_root(&mut root.0, &quotient.0, m) != 0
}

#[no_mangle]
pub unsafe extern "C" fn pp_hidden(out: *mut Mpz, n: *const Mpz, mode: u32) -> c_int {
    if out.is_null() || n.is_null() || (*n).size <= 0 || mode > 1 { return -1; }
    let Some(stock) = wide() else { return -1 };
    let mut d = Integer::new();
    __gmpz_gcd(&mut d.0, n, product());
    if __gmpz_cmp_ui(&d.0, 1) <= 0 || __gmpz_cmp(&d.0, n) == 0 {
        return stock(out, n, 0);
    }
    let mut r = Integer::new();
    let mut h = Integer::new();
    __gmpz_divexact(&mut r.0, n, &d.0);
    if mode == 0 {
        let mut u = Integer::new();
        __gmpz_set(&mut u.0, &d.0);
        saturate(&mut u.0, &mut r.0, &mut h.0);
        if __gmpz_cmp_ui(&r.0, 1) > 0 {
            __gmpz_set(out, &u.0);
        } else {
            __gmpz_set(out, &d.0);
        }
        return 1;
    }
    __gmpz_gcd(&mut h.0, &d.0, &r.0);
    let mut x = Integer::new();
    __gmpz_divexact(&mut x.0, &d.0, &h.0);
    if __gmpz_cmp_ui(&x.0, 1) > 0 {
        __gmpz_set(out, &x.0);
        return 1;
    }
    let m = __gmpz_remove(&mut r.0, n, &d.0);
    if m >= 2 && __gmpz_cmp_ui(&r.0, 1) > 0 {
        if __gmpz_cmp_ui(&r.0, BOUND) <= 0 {
            __gmpz_set(out, &r.0);
            return 1;
        }
        let code = stock(&mut x.0, &r.0, 0);
        if code < 0 { return -1; }
        if code == 1 {
            if __gmpz_cmp_ui(&x.0, 1) <= 0 || __gmpz_cmp(&x.0, &r.0) >= 0 ||
               __gmpz_divisible_p(&r.0, &x.0) == 0 { return -1; }
            if certifies(&x.0, &r.0, m) {
                __gmpz_set(out, &x.0);
                return 1;
            }
            __gmpz_remove(&mut h.0, &r.0, &x.0);
            if certifies(&h.0, &r.0, m) {
                __gmpz_set(out, &h.0);
                return 1;
            }
        }
    }
    __gmpz_set(out, &d.0);
    1
}
