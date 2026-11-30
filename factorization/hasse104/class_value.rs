//! Small input-only reference. Link against FLINT with its native, word-sized
//! fmpz ABI on a 64-bit Unix host. The class polynomial is certified by Arb.
use std::ffi::{c_long, c_ulong};
use std::mem::MaybeUninit;

#[repr(C)]
struct Polynomial {
    coefficients: *mut c_long,
    allocated: c_long,
    length: c_long,
}

#[link(name = "flint")]
extern "C" {
    fn flint_set_num_threads(n: c_long);
    fn fmpz_poly_init(p: *mut Polynomial);
    fn fmpz_poly_clear(p: *mut Polynomial);
    fn acb_modular_hilbert_class_poly(p: *mut Polynomial, d: c_long);
    fn fmpz_poly_get_coeff_fmpz(c: *mut c_long, p: *const Polynomial, i: c_long);
    fn fmpz_fdiv_ui(c: *const c_long, n: c_ulong) -> c_ulong;
    fn fmpz_clear(c: *mut c_long);
}

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

pub(crate) fn class_value(n: u64, j: i64) -> u64 {
    assert!(n >= 3 && n % 2 == 1 && n <= 1_048_575);
    let j = j.rem_euclid(n as i64) as u64;
    let mut p = MaybeUninit::<Polynomial>::uninit();
    // The fmpz value 0 represents an initialized small integer. FLINT owns
    // any limbs allocated by get_coeff and all storage of the polynomial.
    unsafe {
        fmpz_poly_init(p.as_mut_ptr());
        let mut polynomial = p.assume_init();
        acb_modular_hilbert_class_poly(&mut polynomial, -4 * n as c_long);
        let mut c: c_long = 0;
        let mut v = 0;
        for i in (0..polynomial.length).rev() {
            fmpz_poly_get_coeff_fmpz(&mut c, &polynomial, i);
            v = (v * j + fmpz_fdiv_ui(&c, n)) % n;
        }
        fmpz_clear(&mut c);
        fmpz_poly_clear(&mut polynomial);
        v
    }
}

fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    assert_eq!(args.len(), 2, "usage: class-value odd-N(3..1048575) signed-j");
    let n: u64 = args[0].parse().unwrap();
    let j: i64 = args[1].parse().unwrap();
    unsafe { flint_set_num_threads(1) };
    let value = class_value(n, j);
    println!("N={n} j={j} residue={value} gcd={}", gcd(n, value));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn positive_and_overorder_controls() {
        for (n, j, expected) in [(35, 0, 5), (35, 1728, 7), (77, 0, 11), (583, 8000, 1)] {
            assert_eq!(gcd(n, class_value(n, j)), expected);
        }
    }
}
