//! Bounded small cofactor search in known finite power images, with unknown exponent.
use std::ffi::{c_int, c_ulong};
use std::mem::MaybeUninit;

#[repr(C)]
pub struct Mpz {
    alloc: c_int,
    size: c_int,
    limbs: *mut c_ulong,
}
#[link(name="gmp")]
extern "C" {
    fn __gmpz_init(n:*mut Mpz);
    fn __gmpz_clear(n:*mut Mpz);
    fn __gmpz_set_ui(n:*mut Mpz,x:c_ulong);
    fn __gmpz_cmp_ui(n:*const Mpz,x:c_ulong) -> c_int;
    fn __gmpz_get_ui(n:*const Mpz) -> c_ulong;
    fn __gmpz_fdiv_ui(n:*const Mpz,x:c_ulong) -> c_ulong;
    fn __gmpz_divisible_ui_p(n:*const Mpz,x:c_ulong) -> c_int;
    fn __gmpz_divexact_ui(q:*mut Mpz,n:*const Mpz,x:c_ulong);
    fn __gmpz_root(z:*mut Mpz,n:*const Mpz,e:c_ulong) -> c_int;
}

struct Filter {
    prime: u32,
    colors: &'static [u16],
}
struct Wheel {
    e: u64,
    modulus: u64,
    primes: &'static [u32],
    image: &'static [u32],
    filters: &'static [Filter],
}
struct Rule {
    wheel: usize,
    source: usize,
    extra: [usize;3],
}
include!(env!("BROAD_TABLES"));

const BOUND: u64 = (1 << 28) - 1;
struct Integer(Mpz);
impl Integer {
    unsafe fn new() -> Self {
        let mut storage = MaybeUninit::<Mpz>::uninit();
        __gmpz_init(storage.as_mut_ptr());
        Self(storage.assume_init())
    }
}
impl Drop for Integer {
    fn drop(&mut self) {
        unsafe { __gmpz_clear(&mut self.0) }
    }
}

unsafe fn proper(n: *const Mpz, candidate: u64) -> bool {
    candidate > 1 && __gmpz_cmp_ui(n,candidate)>0 && __gmpz_divisible_ui_p(n,candidate)!=0
}

unsafe fn power_quotient(n: *const Mpz, candidate: u64, degree: u64) -> bool {
    let mut quotient = Integer::new();
    let mut root = Integer::new();
    __gmpz_divexact_ui(&mut quotient.0,n,candidate);
    __gmpz_root(&mut root.0,&quotient.0,degree)!=0
}

#[no_mangle]
pub extern "C" fn pp_hidden_init_mode(mode: u32) -> c_int {
    (mode <= 1) as c_int
}

/// Return a proper divisor only after exact divisibility. A miss preserves out.
/// Initialized positive GMP inputs may share storage with the result.
#[no_mangle]
pub unsafe extern "C" fn pp_hidden(out: *mut Mpz,n: *const Mpz,mode: u32) -> c_int {
    if out.is_null() || n.is_null() || mode>1 || (*n).size<=0 { return -1; }
    if __gmpz_cmp_ui(n,3)<=0 { return 0; }
    let (words, rules) = if mode == 0 { (WORDS0, MODE0) } else { (WORDS1, MODE1) };
    let mut cache = [u64::MAX;256];
    let low = if (*n).size==1 { Some(__gmpz_get_ui(n)) } else { None };
    let mut residue = |slot: usize, modulus: u64| -> u64 {
        if let Some(x) = low {
            return x % modulus;
        }
        if cache[slot]==u64::MAX {
            cache[slot]=__gmpz_fdiv_ui(n, words[slot]);
        }
        cache[slot] % modulus
    };
    for rule in rules {
        let w = &WHEELS[rule.wheel];
        let r = residue(rule.source,w.modulus);
        let mut nonunit = false;
        for &p in w.primes {
            let factor = u64::from(p);
            if r % factor == 0 {
                if proper(n,factor) {
                    __gmpz_set_ui(out,factor);
                    return 1;
                }
                nonunit = true;
            }
        }
        if nonunit { continue; }
        let mut colors = [0u16;3];
        for (i,f) in w.filters.iter().enumerate() {
            let factor = u64::from(f.prime);
            let a = residue(rule.extra[i], factor);
            if a==0 {
                if proper(n,factor) {
                    __gmpz_set_ui(out,factor);
                    return 1;
                }
                nonunit=true;
                break;
            }
            colors[i] = f.colors[a as usize];
        }
        if nonunit { continue; }
        for &h in w.image {
            let mut c = r * u64::from(h) % w.modulus;
            while c<=BOUND {
                if c>1 && w.filters.iter().enumerate().all(|(i,f)|
                        f.colors[(c%u64::from(f.prime)) as usize]==colors[i])
                    && proper(n,c) && power_quotient(n,c,w.e) {
                    __gmpz_set_ui(out,c);
                    return 1;
                }
                c += w.modulus;
            }
        }
    }
    0
}
