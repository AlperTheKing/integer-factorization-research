//! Maximal perfect-power decomposition of a positive integer with 64-bit GMP limbs.
use std::ffi::{c_int, c_ulong};
use std::mem::MaybeUninit;

#[cfg(not(all(
    target_pointer_width = "64",
    any(target_os = "linux", target_os = "macos")
)))]
compile_error!("This GMP ABI binding requires LP64 Unix and a nail-free 64-bit limb build.");

#[repr(C)]
pub struct Mpz {
    alloc: c_int,
    size: c_int,
    limbs: *mut c_ulong,
}

#[link(name = "gmp")]
unsafe extern "C" {
    fn __gmpz_init(a: *mut Mpz);
    fn __gmpz_clear(a: *mut Mpz);
    fn __gmpz_set(a: *mut Mpz, b: *const Mpz);
    fn __gmpz_set_ui(a: *mut Mpz, value: c_ulong);
    fn __gmpz_scan1(a: *const Mpz, bit: c_ulong) -> c_ulong;
    fn __gmpz_root(a: *mut Mpz, b: *const Mpz, exponent: c_ulong) -> c_int;
    fn __gmpz_fdiv_ui(a: *const Mpz, modulus: c_ulong) -> c_ulong;
    fn __gmpz_remove(a: *mut Mpz, b: *const Mpz, divisor: *const Mpz) -> c_ulong;
    fn __gmpz_perfect_power_p(a: *const Mpz) -> c_int;
    fn __gmpz_sizeinbase(a: *const Mpz, radix: c_int) -> usize;
}

struct Scratch(Mpz);
impl Scratch {
    fn new() -> Self {
        unsafe {
            let mut z = MaybeUninit::uninit();
            __gmpz_init(z.as_mut_ptr());
            Self(z.assume_init())
        }
    }
}
impl Drop for Scratch {
    fn drop(&mut self) {
        unsafe { __gmpz_clear(&mut self.0) }
    }
}

const EXPONENTS: [u64; 10] = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29];
const ODD_PRIMES: [u64; 9] = [3, 5, 7, 11, 13, 17, 19, 23, 29];
const ALL: u16 = (1 << EXPONENTS.len()) - 1;
const PACK: u64 = {
    let mut value = 1;
    let mut index = 0;
    while index < ODD_PRIMES.len() {
        let p = ODD_PRIMES[index];
        value *= p * p;
        index += 1;
    }
    value
};
const ENTRIES: usize = {
    let mut count = 0;
    let mut index = 0;
    while index < ODD_PRIMES.len() {
        let p = ODD_PRIMES[index] as usize;
        count += p * p;
        index += 1;
    }
    count
};

const fn powmod(mut a: u64, mut e: u64, m: u64) -> u64 {
    let mut p = 1;
    while e != 0 {
        if e % 2 == 1 {
            p = p * a % m;
        }
        a = a * a % m;
        e /= 2;
    }
    p
}

// A clear bit excludes this prime exponent. For units, a prime q coprime
// to phi(p^2) gives a permutation, so its column needs no initialization.
static MASK: [u16; ENTRIES] = {
    let mut table = [ALL; ENTRIES];
    let mut offset = 0;
    let mut i = 0;
    while i < ODD_PRIMES.len() {
        let p = ODD_PRIMES[i];
        let m = p * p;
        let mut j = 0;
        while j < EXPONENTS.len() {
            let q = EXPONENTS[j];
            if (p * (p - 1)) % q == 0 {
                let bit = 1 << j;
                let mut a = 0;
                while a < m {
                    table[offset + a as usize] &= !bit;
                    a += 1;
                }
                a = 0;
                while a < m {
                    table[offset + powmod(a, q, m) as usize] |= bit;
                    a += 1;
                }
            }
            j += 1;
        }
        offset += m as usize;
        i += 1;
    }
    table
};

fn permitted(mask: u16, q: u64) -> bool {
    if q > EXPONENTS[EXPONENTS.len() - 1] {
        return true;
    }
    EXPONENTS
        .binary_search(&q)
        .is_ok_and(|i| mask & (1 << i) != 0)
}

fn is_prime(q: u64) -> bool {
    if q % 2 == 0 {
        return q == 2;
    }
    let mut d = 3;
    while d <= q / d {
        if q % d == 0 {
            return false;
        }
        d += 2;
    }
    true
}

unsafe fn take_root(base: *mut Mpz, scratch: &mut Scratch, q: u64) -> bool {
    if __gmpz_root(&mut scratch.0, base, q) == 0 {
        return false;
    }
    __gmpz_set(base, &scratch.0);
    true
}

fn exponent_result(e: u64) -> c_int {
    c_int::try_from(e).unwrap_or(-2)
}

// All still possible exponents divide bound. Try the full bound first; when
// that fails, only prime factors of the bound need to be inspected.
unsafe fn from_valuation(base: *mut Mpz, mut bound: u64, mask: u16) -> c_int {
    for (i, &q) in EXPONENTS.iter().enumerate() {
        if mask & (1 << i) == 0 {
            while bound % q == 0 {
                bound /= q;
            }
        }
    }
    if bound == 1 {
        return 1;
    }
    let mut scratch = Scratch::new();
    if take_root(base, &mut scratch, bound) {
        return exponent_result(bound);
    }
    if is_prime(bound) {
        return 1;
    }
    let mut exponent = 1;
    let mut remaining = bound;
    let mut q = 2;
    while q <= remaining / q {
        if remaining % q == 0 {
            let mut divides = true;
            while remaining % q == 0 {
                remaining /= q;
                if divides {
                    divides = take_root(base, &mut scratch, q);
                    if divides {
                        exponent *= q;
                    }
                }
            }
        }
        q = if q == 2 { 3 } else { q + 2 };
    }
    if remaining > 1 && take_root(base, &mut scratch, remaining) {
        exponent *= remaining;
    }
    exponent_result(exponent)
}

// Every possible underlying base is at least 2^min_base_log. Traversing
// prime roots in ascending order recovers every prime in the maximal exponent.
unsafe fn from_roots(base: *mut Mpz, mask: u16, min_base_log: usize) -> c_int {
    let upper = |x| (__gmpz_sizeinbase(x, 2) - 1) / min_base_log;
    let mut limit = upper(base) as u64;
    // Once the bound fits the table, try the surviving roots directly.
    // The GMP baseline (min_base_log == 1) always uses the predicate.
    let predicate = min_base_log == 1 || limit >= 31;
    if predicate && __gmpz_perfect_power_p(base) == 0 {
        return 1;
    }
    if limit < 31 && !EXPONENTS.iter().any(|&q| q <= limit && permitted(mask, q)) {
        return 1;
    }
    let mut scratch = Scratch::new();
    let mut exponent = 1u64;
    let mut q = 2;
    while q <= limit {
        if permitted(mask, q) && is_prime(q) {
            while q <= limit && take_root(base, &mut scratch, q) {
                exponent *= q; // bounded by floor(log2(original input))
                if exponent > c_int::MAX as u64 {
                    return -2;
                }
                limit = upper(base) as u64;
                if predicate && __gmpz_perfect_power_p(base) == 0 {
                    return exponent_result(exponent);
                }
            }
        }
        q = if q == 2 { 3 } else { q + 2 };
    }
    exponent_result(exponent)
}

unsafe fn screened(base: *mut Mpz) -> c_int {
    let low = *(*base).limbs;
    if low & 3 == 2 {
        return 1;
    }
    // Each p^2 divides PACK. A residue divisible by p but not p^2 proves
    // that the maximal exponent divides one.
    let residue = if (*base).size == 1 {
        low
    } else {
        __gmpz_fdiv_ui(base, PACK)
    };
    let mut mask = if low & 1 != 0 && low & 7 != 1 {
        ALL & !1
    } else {
        ALL
    };
    let mut offset = 0;
    let mut anchor = None;
    for p in ODD_PRIMES {
        let square = p * p;
        let r = residue % square;
        if r != 0 && r % p == 0 {
            return 1;
        }
        if r == 0 && anchor.is_none() {
            anchor = Some(p);
        }
        mask &= MASK[offset + r as usize];
        offset += square as usize;
    }
    if low & 1 == 0 {
        return from_valuation(base, __gmpz_scan1(base, 0), mask);
    }
    if let Some(p) = anchor {
        let mut prime = Scratch::new();
        let mut quotient = Scratch::new();
        __gmpz_set_ui(&mut prime.0, p);
        let bound = __gmpz_remove(&mut quotient.0, base, &prime.0);
        return from_valuation(base, bound, mask);
    }
    // The integer and every positive integral root are coprime to all
    // primes through 29. A nontrivial such root is at least 31 >= 2^4.
    from_roots(base, mask, 4)
}

/// Both arguments are initialized GMP integers; aliasing is allowed.
/// Returns the maximal k in n = base^k, 1 for n=1, -1 on invalid input
/// and -2 when k cannot be represented by the public int return type.
#[no_mangle]
pub unsafe extern "C" fn pp_rust(base: *mut Mpz, n: *const Mpz, method: u32) -> c_int {
    if base.is_null() || n.is_null() || method > 1 || (*n).size <= 0 {
        return -1;
    }
    __gmpz_set(base, n);
    if (*base).size == 1 && *(*base).limbs == 1 {
        return 1;
    }
    if method == 0 {
        from_roots(base, ALL, 1)
    } else {
        screened(base)
    }
}
