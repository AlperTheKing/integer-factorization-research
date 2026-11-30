//! Exact smoothness classifier for unsigned 64-bit quotient magnitudes, backed by GMP.
//! C ABI accepts a strictly increasing prime base. Release with norm_screen_free.
//! Each call owns its tree workspace; a prepared base can be shared read-only.
use std::ffi::{c_int, c_ulong};
use std::{ptr, slice};

const BLOCK: usize = 64;
const _: () = assert!(std::mem::size_of::<c_ulong>() == 8);

#[repr(C)]
struct Gmp {
    alloc: c_int,
    size: c_int,
    limbs: *mut c_ulong,
}
#[link(name = "gmp")]
extern "C" {
    fn __gmpz_init_set_ui(z: *mut Gmp, n: c_ulong);
    fn __gmpz_clear(z: *mut Gmp);
    fn __gmpz_mul(z: *mut Gmp, a: *const Gmp, b: *const Gmp);
    fn __gmpz_mul_ui(z: *mut Gmp, a: *const Gmp, b: c_ulong);
    fn __gmpz_mod(z: *mut Gmp, a: *const Gmp, b: *const Gmp);
    fn __gmpz_fdiv_ui(a: *const Gmp, b: c_ulong) -> c_ulong;
}
struct Integer(Gmp);
impl Integer {
    fn word(x: u64) -> Self {
        let mut raw = Gmp { alloc: 0, size: 0, limbs: ptr::null_mut() };
        unsafe { __gmpz_init_set_ui(&mut raw, x) };
        Self(raw)
    }
    fn mul_word(&mut self, x: u64) {
        let raw = ptr::addr_of_mut!(self.0);
        unsafe { __gmpz_mul_ui(raw, raw, x) };
    }
    fn product(x: &Self, y: &Self) -> Self {
        let mut z = Self::word(0);
        unsafe { __gmpz_mul(&mut z.0, &x.0, &y.0) };
        z
    }
    fn rem(x: &Self, y: &Self) -> Self {
        let mut z = Self::word(0);
        unsafe { __gmpz_mod(&mut z.0, &x.0, &y.0) };
        z
    }
    fn rem_word(&self, x: u64) -> u64 {
        unsafe { __gmpz_fdiv_ui(&self.0, x) }
    }
}
impl Drop for Integer {
    fn drop(&mut self) {
        unsafe { __gmpz_clear(&mut self.0) };
    }
}

pub struct Screen {
    universal_multiple: Integer,
}

fn prime(p: u32) -> bool {
    if p <= 2 || p % 2 == 0 {
        return p == 2;
    }
    let mut d = 3;
    while d <= p / d {
        if p % d == 0 {
            return false;
        }
        d += 2;
    }
    true
}

impl Screen {
    fn new(primes: &[u32]) -> Option<Self> {
        let mut product = Integer::word(1);
        let mut prev = 0;
        for &p in primes {
            if p <= prev || !prime(p) {
                return None;
            }
            prev = p;
            let mut power = u64::from(p);
            while let Some(v) = power.checked_mul(u64::from(p)) {
                power = v;
            }
            product.mul_word(power);
        }
        Some(Self { universal_multiple: product })
    }

    fn block(&self, values: &[u64], answers: &mut [u8]) {
        // The last block can be shorter or contain an odd number of nodes at any level.
        if values.len() == 1 {
            answers[0] = u8::from(values[0] > 0 && self.universal_multiple.rem_word(values[0]) == 0);
            return;
        }
        // The bottom "leaf" pairs are divided using native word divisors at descent.
        let mut levels: Vec<Vec<Integer>> = vec![values.chunks(2).map(|pair| {
            let mut pair_product = Integer::word(pair[0].max(1));
            if pair.len() == 2 {
                pair_product.mul_word(pair[1].max(1));
            }
            pair_product
        }).collect()];
        while levels.last().unwrap().len() > 1 {
            let current = levels.last().unwrap();
            let next = current.chunks(2).map(|pair| {
                if pair.len() == 2 {
                    Integer::product(&pair[0], &pair[1])
                } else {
                    // A single node still needs a copy in the next, shallower level.
                    Integer::product(&pair[0], &Integer::word(1))
                }
            }).collect();
            levels.push(next);
        }
        let root = levels.pop().unwrap();
        let mut residues = vec![Integer::rem(&self.universal_multiple, &root[0])];
        while let Some(nodes) = levels.pop() {
            residues = nodes.iter().enumerate().map(|(i, modulus)| {
                Integer::rem(&residues[i / 2], modulus)
            }).collect();
        }
        for (i, &q) in values.iter().enumerate() {
            answers[i] = u8::from(q > 0 && residues[i / 2].rem_word(q) == 0);
        }
    }
}

/// If len > 0, primes must address len initialized u32 values. Null signals an invalid base.
#[no_mangle]
pub unsafe extern "C" fn norm_screen_new(primes: *const u32, len: usize) -> *mut Screen {
    if len > isize::MAX as usize / std::mem::size_of::<u32>() || len > 0 && primes.is_null() {
        return ptr::null_mut();
    }
    let base = if len == 0 { &[] } else { slice::from_raw_parts(primes, len) };
    Screen::new(base).map_or(ptr::null_mut(), |s| Box::into_raw(Box::new(s)))
}

/// arrays must be disjoint and each valid for len elements; 0 has verdict false, 1 true.
/// Returns 0 on success or -1 for a null required pointer or excessive array length.
#[no_mangle]
pub unsafe extern "C" fn norm_screen_test(
    screen: *const Screen, input: *const u64, output: *mut u8, len: usize,
) -> c_int {
    if screen.is_null() || len > isize::MAX as usize / std::mem::size_of::<u64>() {
        return -1;
    }
    if len == 0 {
        return 0;
    }
    if input.is_null() || output.is_null() {
        return -1;
    }
    let values = slice::from_raw_parts(input, len);
    let answers = slice::from_raw_parts_mut(output, len);
    for (block, dst) in values.chunks(BLOCK).zip(answers.chunks_mut(BLOCK)) {
        (*screen).block(block, dst);
    }
    0
}

/// Release an exclusively owned live handle once. Null is tolerated.
#[no_mangle]
pub unsafe extern "C" fn norm_screen_free(screen: *mut Screen) {
    if !screen.is_null() {
        drop(Box::from_raw(screen));
    }
}
