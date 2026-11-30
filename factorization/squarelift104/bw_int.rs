//! Owning wrapper for the documented GMP mpz_t ABI. All inputs are initialized.
use std::cmp::Ordering;
use std::ffi::{CStr, CString, c_char, c_int, c_ulong, c_void};
use std::mem::MaybeUninit;

#[repr(C)]
struct Repr {
    allocation: c_int,
    size: c_int,
    limbs: *mut c_void,
}
#[link(name = "gmp")]
unsafe extern "C" {
    fn __gmpz_init(z: *mut Repr);
    fn __gmpz_clear(z: *mut Repr);
    fn __gmpz_set_str(z: *mut Repr, text: *const c_char, base: c_int) -> c_int;
    fn __gmpz_sizeinbase(z: *const Repr, base: c_int) -> usize;
    fn __gmpz_get_str(s: *mut c_char, base: c_int, z: *const Repr) -> *mut c_char;
    fn __gmpz_cmp(a: *const Repr, b: *const Repr) -> c_int;
    fn __gmpz_add(z: *mut Repr, a: *const Repr, b: *const Repr);
    fn __gmpz_sub(z: *mut Repr, a: *const Repr, b: *const Repr);
    fn __gmpz_mul(z: *mut Repr, a: *const Repr, b: *const Repr);
    fn __gmpz_mul_ui(z: *mut Repr, a: *const Repr, b: c_ulong);
    fn __gmpz_abs(z: *mut Repr, a: *const Repr);
    fn __gmpz_gcd(z: *mut Repr, a: *const Repr, b: *const Repr);
    fn __gmpz_mod(z: *mut Repr, a: *const Repr, b: *const Repr);
    fn __gmpz_divexact(z: *mut Repr, a: *const Repr, b: *const Repr);
    fn __gmpz_divisible_p(a: *const Repr, b: *const Repr) -> c_int;
    fn __gmpz_invert(z: *mut Repr, a: *const Repr, b: *const Repr) -> c_int;
    fn __gmpz_sqrt(z: *mut Repr, a: *const Repr);
}

pub struct Int(Repr);
impl Drop for Int {
    fn drop(&mut self) {
        unsafe { __gmpz_clear(&mut self.0) }
    }
}
impl PartialEq for Int {
    fn eq(&self, b: &Self) -> bool {
        unsafe { __gmpz_cmp(&self.0, &b.0) == 0 }
    }
}
impl Eq for Int {}
impl PartialOrd for Int {
    fn partial_cmp(&self, b: &Self) -> Option<Ordering> {
        Some(self.cmp(b))
    }
}
impl Ord for Int {
    fn cmp(&self, b: &Self) -> Ordering {
        unsafe { __gmpz_cmp(&self.0, &b.0) }.cmp(&0)
    }
}
type Binary = unsafe extern "C" fn(*mut Repr, *const Repr, *const Repr);
impl Int {
    pub fn zero() -> Self {
        let mut z = MaybeUninit::<Repr>::uninit();
        unsafe {
            __gmpz_init(z.as_mut_ptr());
            Self(z.assume_init())
        }
    }
    pub fn read(s: &str) -> Self {
        let mut z = Self::zero();
        let buf = CString::new(s).expect("invalid integer");
        assert_eq!(
            unsafe { __gmpz_set_str(&mut z.0, buf.as_ptr(), 10) },
            0,
            "invalid decimal integer"
        );
        z
    }
    pub fn small(&self) -> i128 {
        let len = unsafe { __gmpz_sizeinbase(&self.0, 10) } + 2;
        let mut buf = vec![0u8; len];
        unsafe {
            __gmpz_get_str(buf.as_mut_ptr().cast(), 10, &self.0);
            CStr::from_ptr(buf.as_ptr().cast())
                .to_str()
                .unwrap()
                .parse()
                .expect("outside i128 range")
        }
    }
    fn binary(&self, b: &Self, op: Binary) -> Self {
        let mut z = Self::zero();
        unsafe { op(&mut z.0, &self.0, &b.0) };
        z
    }
    pub fn add(&self, b: &Self) -> Self {
        self.binary(b, __gmpz_add)
    }
    pub fn sub(&self, b: &Self) -> Self {
        self.binary(b, __gmpz_sub)
    }
    pub fn mul(&self, b: &Self) -> Self {
        self.binary(b, __gmpz_mul)
    }
    pub fn gcd(&self, b: &Self) -> Self {
        self.binary(b, __gmpz_gcd)
    }
    pub fn rem(&self, b: &Self) -> Self {
        assert!(b.0.size > 0);
        self.binary(b, __gmpz_mod)
    }
    pub fn div(&self, b: &Self) -> Self {
        assert!(b.0.size != 0 && unsafe { __gmpz_divisible_p(&self.0, &b.0) } != 0);
        self.binary(b, __gmpz_divexact)
    }
    pub fn scale(&self, k: c_ulong) -> Self {
        let mut z = Self::zero();
        unsafe { __gmpz_mul_ui(&mut z.0, &self.0, k) };
        z
    }
    pub fn abs(&self) -> Self {
        let mut z = Self::zero();
        unsafe { __gmpz_abs(&mut z.0, &self.0) };
        z
    }
    pub fn sqrt(&self) -> Self {
        assert!(self.0.size >= 0);
        let mut z = Self::zero();
        unsafe { __gmpz_sqrt(&mut z.0, &self.0) };
        z
    }
    pub fn inverse(&self, m: &Self) -> Self {
        assert!(m.0.size > 0);
        let mut z = Self::zero();
        assert!(unsafe { __gmpz_invert(&mut z.0, &self.0, &m.0) } != 0);
        z
    }
}
