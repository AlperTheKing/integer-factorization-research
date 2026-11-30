//! Fixed, bounded Lucas trace collision probes for unsigned 128-bit integers.

use std::ffi::{c_char, CStr};
include!(env!("CROSS_RING")); // existing Ring and gcd_odd from rho_shape.rs

const ODD_M: u128 = 0x872f5c43cbd879b2d7a52c32d526d03;

impl Ring {
    #[inline(always)]
    fn sub(&self, x: u128, y: u128) -> u128 {
        if x >= y { x - y } else { self.n - (y - x) }
    }

    // Compute (one/den) mod n. The quotient-remainder form avoids a
    // potentially overflowing product n*k on full-width inputs.
    fn inverse_small(&self, den: u128) -> u128 {
        let (q, r) = (self.n / den, self.n % den);
        let (xq, xr) = (self.one / den, self.one % den);
        let k = (0..den).find(|k| (xr + k*r) % den == 0).unwrap();
        xq + k*q + (xr + k*r)/den
    }
}

fn powered_trace<const FULL: bool>(r: &Ring, t: u128, two: u128) -> u128 {
    // For odd M/64, keep adjacent V_j,V_(j+1). The final six bits of
    // M are zero and require only V_(2j) = V_j^2 - 2.
    let mut a = t;
    let mut b = r.sub(r.mul::<FULL>(t, t), two);
    for bit in (0..(ODD_M.ilog2())).rev() {
        let mid = r.sub(r.mul::<FULL>(a, b), t);
        if (ODD_M >> bit) & 1 == 0 {
            a = r.sub(r.mul::<FULL>(a, a), two);
            b = mid;
        } else {
            b = r.sub(r.mul::<FULL>(b, b), two);
            a = mid;
        }
    }
    for _ in 0..6 {
        a = r.sub(r.mul::<FULL>(a, a), two);
    }
    a
}

fn multiples<const FULL: bool>(r: &Ring, first: u128, two: u128, width: usize) -> [u128; 12] {
    let mut out = [0; 12];
    let mut previous = two;
    let mut current = first;
    out[0] = current;
    for item in &mut out[1..width] {
        let next = r.sub(r.mul::<FULL>(first, current), previous);
        *item = next;
        previous = current;
        current = next;
    }
    out
}

fn proper(n: u128, d: u128) -> Option<u128> {
    (d > 1 && d < n).then_some(d)
}

// None selects solo65; Some(0) selects twin; 1, 4, 12 add the grid.
fn probe<const FULL: bool>(r: &Ring, width: Option<usize>) -> Option<u128> {
    let n = r.n;
    if n % 5 == 0 { return proper(n, 5); }
    let two = r.add(r.one, r.one);
    let u = powered_trace::<FULL>(r, r.add(r.one, r.inverse_small(5)), two);
    if let Some(d) = proper(n, gcd_odd(n, u.abs_diff(two))) { return Some(d); }
    let width = width?;
    if n % 17 == 0 { return proper(n, 17); }
    let inv = r.inverse_small(17);
    let twice = r.add(inv, inv);
    let v = powered_trace::<FULL>(r, r.sub(two, r.add(twice, twice)), two);
    if let Some(d) = proper(n, gcd_odd(n, v.abs_diff(two))) { return Some(d); }
    if width == 0 { return None; }
    if width == 1 { return proper(n, gcd_odd(n, u.abs_diff(v))); }
    let left = multiples::<FULL>(r, u, two, width);
    let right = multiples::<FULL>(r, v, two, width);
    let mut product = r.one;
    for x in &left[..width] {
        for y in &right[..width] {
            product = r.mul::<FULL>(product, x.abs_diff(*y));
        }
    }
    let d = gcd_odd(n, product);
    if d != n { return proper(n, d); }
    for x in &left[..width] {
        for y in &right[..width] {
            if let Some(d) = proper(n, gcd_odd(n, x.abs_diff(*y))) { return Some(d); }
        }
    }
    None
}

/// Both strings must be NUL-terminated. Output must hold 33 bytes.
#[no_mangle]
pub unsafe extern "C" fn cross_probe(stage: *const c_char, n_hex: *const c_char, out: *mut c_char) -> i32 {
    if stage.is_null() || n_hex.is_null() || out.is_null() { return -1; }
    *out = 0;
    let width = match CStr::from_ptr(stage).to_bytes() {
        b"solo65" => None,
        b"twin" => Some(0),
        b"cross1" => Some(1),
        b"cross4" => Some(4),
        b"cross12" => Some(12),
        _ => return -1,
    };
    let digits = CStr::from_ptr(n_hex).to_bytes();
    if digits.len() > 32 || digits.is_empty() || !digits.iter().all(u8::is_ascii_hexdigit) { return -1; }
    let n = u128::from_str_radix(std::str::from_utf8_unchecked(digits), 16).unwrap();
    if n < 2 { return -1; }
    let factor = if n % 2 == 0 {
        proper(n, 2)
    } else if n >> 127 == 0 {
        probe::<false>(&Ring::new(n), width)
    } else {
        probe::<true>(&Ring::new(n), width)
    };
    let Some(mut f) = factor else { return 0; };
    debug_assert!(f > 1 && f < n && n % f == 0);
    let len = (f.ilog2() as usize)/4 + 1;
    *out.add(len) = 0;
    for i in (0..len).rev() {
        *out.add(i) = b"0123456789abcdef"[(f & 15) as usize] as c_char;
        f >>= 4;
    }
    1
}
