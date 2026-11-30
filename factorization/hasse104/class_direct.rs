//! Certified scalar evaluations of the Hilbert class polynomial of discriminant −4n.
//! The caller runs FLINT on one thread and links class_arb.c against the same library.
use std::ffi::c_int;

#[repr(C)]
struct FormOrbit {
    a: u64,
    b: u64,
    multiplicity: u64,
}

#[link(name = "flint")]
extern "C" {
    fn class_arb_attempt(
        n: u64,
        j: i64,
        forms: *const FormOrbit,
        length: usize,
        precision: i64,
        cube_root: c_int,
        residue: *mut u64,
    ) -> c_int;
}

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

// Primitive, positive, reduced forms [a,b,c] with one choice of sign for b.
// Only the three boundary cases are equivalent to their conjugate.
fn conjugate_orbits(n: u64) -> Vec<FormOrbit> {
    let mut forms = Vec::new();
    let mut a = 1u64;
    while 3 * (a as u128).pow(2) <= 4 * n as u128 {
        for b in (0..=a).step_by(2) {
            let ac = n as u128 + (b as u128 / 2).pow(2);
            if ac % a as u128 != 0 {
                continue;
            }
            let c = (ac / a as u128) as u64;
            if a <= c && gcd(gcd(a, b), c) == 1 {
                let multiplicity = if b == 0 || b == a || a == c { 1 } else { 2 };
                forms.push(FormOrbit { a, b, multiplicity });
            }
        }
        a += 1;
    }
    forms
}

// The floating point estimate only selects a starting precision. Every result
// passes Arb's unique-integer test at the precision actually used.
fn initial_precision(n: u64, j: i64, forms: &[FormOrbit], cube_root: bool) -> i64 {
    let leading = std::f64::consts::TAU * (n as f64).sqrt() / std::f64::consts::LN_2;
    let evaluation = (j.unsigned_abs() as f64 + 1.0).log2();
    let bits: f64 = forms
        .iter()
        .map(|f| f.multiplicity as f64 * (leading / f.a as f64).max(evaluation))
        .sum();
    let degree = if cube_root { 3.0 } else { 1.0 };
    (1.005 * bits / degree).ceil() as i64 + 32
}

fn certified(
    n: u64,
    j: i64,
    forms: &[FormOrbit],
    cube_root: bool,
    mut precision: i64,
) -> (u64, usize) {
    let mut attempts = 0;
    loop {
        attempts += 1;
        let mut residue = 0;
        // The native function borrows forms for this call and releases all
        // locally owned balls and integer limbs before returning.
        let status = unsafe {
            class_arb_attempt(
                n,
                j,
                forms.as_ptr(),
                forms.len(),
                precision,
                cube_root as c_int,
                &mut residue,
            )
        };
        match status {
            1 => return (residue, attempts),
            0 => precision = precision.checked_mul(2).expect("precision overflow"),
            _ => panic!("a boundary form's j-ball excluded the real axis"),
        }
    }
}

fn evaluate(n: u64, j: i64, cube_root: bool) -> (u64, usize) {
    assert!(n > 0, "discriminant must be negative");
    let forms = conjugate_orbits(n);
    let precision = initial_precision(n, j, &forms, cube_root);
    certified(n, j, &forms, cube_root, precision)
}

/// Returns H_{−4n}(j) modulo n and the number of precision attempts.
pub fn direct_value(n: u64, j: i64) -> (u64, usize) {
    evaluate(n, j, false)
}

pub(crate) fn uses_cube_root(n: u64, j: i64) -> bool {
    j == 0 && n % 3 != 0
}

/// Return the class degree, conjugation-orbit count and both working precisions
/// selected before Arb certification. This diagnostic does no ball evaluation.
pub(crate) fn precision_profile(n: u64, j: i64) -> (u64, usize, i64, i64) {
    let forms = conjugate_orbits(n);
    let degree = forms.iter().map(|form| form.multiplicity).sum();
    let full = initial_precision(n, j, &forms, false);
    let compact = initial_precision(n, j, &forms, uses_cube_root(n, j));
    (degree, forms.len(), full, compact)
}

/// For j = 0 and 3 ∤ n the gamma_2 class invariant gives a signed integer
/// cube root of H_{−4n}(0). Returns that root modulo n. Other inputs return
/// the ordinary scalar value. The second component counts precision attempts.
pub fn compact_value(n: u64, j: i64) -> (u64, usize) {
    evaluate(n, j, uses_cube_root(n, j))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_class_polynomial_controls() {
        // PARI polclass(-4*n), direct signed evaluation and integer cube root.
        for (n, j, degree, direct, compact) in [
            (2, 8000, 1, 0, 0),
            (5, 1728, 2, 4, 4),
            (6, 0, 2, 0, 0),
            (7, 0, 1, 1, 4),
            (35, 0, 6, 15, 30),
            (35, 1728, 6, 14, 14),
            (77, 0, 8, 22, 44),
            (143, 0, 10, 77, 121),
            (583, 0, 8, 221, 188),
            (583, 8000, 8, 333, 333),
            (391, -3375, 14, 170, 170),
            (1001, 0, 40, 638, 737),
            (1001, 1, 40, 737, 737),
        ] {
            assert_eq!(
                conjugate_orbits(n)
                    .iter()
                    .map(|f| f.multiplicity)
                    .sum::<u64>(),
                degree
            );
            assert_eq!(direct_value(n, j).0, direct);
            assert_eq!(compact_value(n, j).0, compact);
        }
    }

    #[test]
    fn imprecise_enclosures_retry() {
        let forms = conjugate_orbits(1001);
        for (mode, expected) in [(false, 638), (true, 737)] {
            let (value, attempts) = certified(1001, 0, &forms, mode, 24);
            assert_eq!(value, expected);
            assert!(attempts > 1);
        }
    }
}
