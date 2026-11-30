//! Recover a small multiplier of an exact power after learning a proper divisor.
use std::ffi::{c_int, c_ulong};
use std::mem::MaybeUninit;
use std::sync::OnceLock;

#[repr(C)]
pub struct Mpz {
    alloc: c_int,
    size: c_int,
    limbs: *mut c_ulong,
}

#[link(name = "gmp")]
extern "C" {
    fn __gmpz_init(n: *mut Mpz);
    fn __gmpz_clear(n: *mut Mpz);
    fn __gmpz_set(n: *mut Mpz, a: *const Mpz);
    fn __gmpz_set_ui(n: *mut Mpz, a: c_ulong);
    fn __gmpz_get_ui(n: *const Mpz) -> c_ulong;
    fn __gmpz_cmp(a: *const Mpz, b: *const Mpz) -> c_int;
    fn __gmpz_cmp_ui(a: *const Mpz, b: c_ulong) -> c_int;
    fn __gmpz_divisible_p(a: *const Mpz, b: *const Mpz) -> c_int;
    fn __gmpz_divisible_ui_p(a: *const Mpz, b: c_ulong) -> c_int;
    fn __gmpz_fdiv_ui(a: *const Mpz, b: c_ulong) -> c_ulong;
    fn __gmpz_divexact_ui(q: *mut Mpz, a: *const Mpz, b: c_ulong);
    fn __gmpz_remove(q: *mut Mpz, a: *const Mpz, b: *const Mpz) -> c_ulong;
    fn __gmpz_root(q: *mut Mpz, a: *const Mpz, k: c_ulong) -> c_int;
    fn __gmpz_swap(a: *mut Mpz, b: *mut Mpz);
}

struct Integer(Mpz);
impl Integer {
    fn new() -> Self {
        let mut storage = MaybeUninit::<Mpz>::uninit();
        unsafe {
            __gmpz_init(storage.as_mut_ptr());
            Self(storage.assume_init())
        }
    }
}
impl Drop for Integer {
    fn drop(&mut self) {
        unsafe { __gmpz_clear(&mut self.0) }
    }
}

struct Filter {
    q: u32,
    colors: &'static [u16],
}
struct Wheel {
    e: usize,
    bound: u64,
    steps: usize,
    modulus: u64,
    primes: &'static [u32],
    images: &'static [u32],
    filters: &'static [Filter],
}
include!(env!("VALUATION_TABLES"));

const BOUND: u64 = (1 << 28) - 1;
const MAX_DEGREE: usize = 128;
static POLICY: OnceLock<[Option<&'static Wheel>; MAX_DEGREE + 1]> = OnceLock::new();

fn policy() -> &'static [Option<&'static Wheel>; MAX_DEGREE + 1] {
    POLICY.get_or_init(|| std::array::from_fn(|m| {
        WHEELS.iter().filter(|w| m > 1 && m % w.e == 0)
            .min_by_key(|w| (std::cmp::Reverse(w.bound), w.steps, w.e))
    }))
}

#[no_mangle]
pub extern "C" fn pp_refine_init() -> c_int {
    policy();
    1
}

/// Input n,d must be initialized GMP integers. On success set out=c only after
/// establishing n/c is a power. On a miss keep the caller's previous divisor.
#[no_mangle]
pub unsafe extern "C" fn pp_refine(out: *mut Mpz, n: *const Mpz, d: *const Mpz) -> c_int {
    if out.is_null() || n.is_null() || d.is_null() || __gmpz_cmp_ui(d, 1) <= 0
        || __gmpz_cmp(n, d) <= 0 {
        return 0;
    }
    let mut residual = Integer::new();
    let m = __gmpz_remove(&mut residual.0, n, d);
    if m < 2 || __gmpz_cmp_ui(&residual.0, 1) <= 0 {
        return 0;
    }
    // If r is small, n/r=d^m directly. remove's maximality gives d ∤ r.
    if __gmpz_cmp_ui(&residual.0, BOUND) <= 0 {
        __gmpz_set(out, &residual.0);
        return 1;
    }
    if m as usize > MAX_DEGREE {
        return 0;
    }
    let Some(w) = policy()[m as usize] else { return 0; };
    let mut cleaned = Integer::new();
    __gmpz_set(&mut cleaned.0, &residual.0);
    let mut scratch = Integer::new();
    let mut small = Integer::new();
    let mut multiplier = 1u64;
    // Clear nonunits first. v_p(r) mod m belongs to the minimal multiplier;
    // every removed multiple of m belongs to the power.
    for p in w.primes.iter().copied().chain(w.filters.iter().map(|filter| filter.q)) {
        let p = u64::from(p);
        if __gmpz_divisible_ui_p(&cleaned.0, p) == 0 { continue; }
        __gmpz_set_ui(&mut small.0, p);
        let power = __gmpz_remove(&mut scratch.0, &cleaned.0, &small.0);
        __gmpz_swap(&mut cleaned.0, &mut scratch.0);
        for _ in 0..(power % m) {
            if multiplier > w.bound / p { return 0; }
            multiplier *= p;
        }
    }
    let limit = w.bound / multiplier;
    let residue = __gmpz_fdiv_ui(&cleaned.0, w.modulus);
    let mut colors = [0u16; 3];
    for (i,f) in w.filters.iter().enumerate() {
        let r = __gmpz_fdiv_ui(&cleaned.0, u64::from(f.q));
        colors[i] = f.colors[r as usize];
    }
    for &h in w.images {
        let mut c = residue * u64::from(h) % w.modulus;
        while c <= limit {
            if c != 0 && c * multiplier > 1
                && w.filters.iter().enumerate().all(|(i,f)|
                    colors[i] == f.colors[(c % u64::from(f.q)) as usize])
                && __gmpz_divisible_ui_p(&cleaned.0, c) != 0 {
                __gmpz_divexact_ui(&mut scratch.0, &cleaned.0, c);
                if __gmpz_root(&mut small.0, &scratch.0, m) != 0 {
                    __gmpz_set_ui(out, c * multiplier);
                    return 1;
                }
            }
            c += w.modulus;
        }
    }
    0
}
