//! Scalar Williams experiments using the square of a unit of norm minus one.
use std::ffi::{c_char, CStr};
include!(env!("TORUS_RING"));

const M_ODD: u128 = 0x872f5c43cbd879b2d7a52c32d526d03;
const BABIES: [usize; 4] = [1, 7, 11, 13];

fn sub(n: u128, x: u128, y: u128) -> u128 {
    if x >= y {
        x - y
    } else {
        n - (y - x)
    }
}

fn jacobi(mut a: u128, mut n: u128) -> i32 {
    let mut sign = 1;
    while a != 0 {
        let shift = a.trailing_zeros();
        if shift % 2 != 0 && matches!(n % 8, 3 | 5) {
            sign = -sign;
        }
        a >>= shift;
        if a % 4 == 3 && n % 4 == 3 {
            sign = -sign;
        }
        (a, n) = (n % a, a);
    }
    if n == 1 {
        sign
    } else {
        0
    }
}

fn base(n: u128, adapt: bool) -> Result<u32, u128> {
    for a in 1..=if adapt { 24u32 } else { 1 } {
        let d = u128::from(a * a + 4);
        match jacobi(d, n) {
            -1 => return Ok(a),
            0 => {
                let g = gcd_odd(n, d);
                if g > 1 && g < n {
                    return Err(g);
                }
            }
            _ => (),
        }
    }
    Ok(1)
}

fn small(r: &Ring, mut x: u32) -> u128 {
    let mut term = r.one;
    let mut result = 0;
    while x != 0 {
        if x & 1 != 0 {
            result = r.add(result, term);
        }
        x >>= 1;
        if x != 0 {
            term = r.add(term, term);
        }
    }
    result
}

fn odd_endpoint<const FULL: bool>(r: &Ring, t: u128, two: u128) -> u128 {
    let mut v = t;
    let mut w = sub(r.n, r.mul::<FULL>(t, t), two);
    for bit in (0..M_ODD.ilog2()).rev() {
        let mid = sub(r.n, r.mul::<FULL>(v, w), t);
        if M_ODD >> bit & 1 == 0 {
            v = sub(r.n, r.mul::<FULL>(v, v), two);
            w = mid;
        } else {
            w = sub(r.n, r.mul::<FULL>(w, w), two);
            v = mid;
        }
    }
    v
}

fn proper(n: u128, d: u128) -> Option<u128> {
    (d > 1 && d < n).then_some(d)
}

fn grid<const FULL: bool>(r: &Ring, x: u128, two: u128) -> Option<u128> {
    let mut values = [0u128; 16];
    values[0] = two;
    values[1] = x;
    for i in 2..values.len() {
        values[i] = sub(r.n, r.mul::<FULL>(x, values[i - 1]), values[i - 2]);
    }
    let stride = sub(r.n, r.mul::<FULL>(values[15], values[15]), two);
    let mut last = two;
    let mut current = stride;
    let mut terms = [0u128; 32];
    let mut used = 0;
    let mut product = r.one;
    for k in 0..=54 {
        for j in BABIES {
            let diff = if k == 0 {
                values[j].abs_diff(two)
            } else {
                current.abs_diff(values[j])
            };
            terms[used] = diff;
            used += 1;
            product = r.mul::<FULL>(product, diff);
            if used == terms.len() || (k == 54 && j == 13) {
                let d = gcd_odd(r.n, product);
                if let Some(f) = proper(r.n, d) {
                    return Some(f);
                }
                if d == r.n {
                    for term in &terms[..used] {
                        if let Some(f) = proper(r.n, gcd_odd(r.n, *term)) {
                            return Some(f);
                        }
                    }
                }
                used = 0;
                product = r.one;
            }
        }
        if k != 0 {
            (last, current) = (current, sub(r.n, r.mul::<FULL>(stride, current), last));
        }
    }
    None
}

fn attempt<const FULL: bool>(r: &Ring, adapt: bool, signed: bool, wheel: bool) -> Option<u128> {
    let a = match base(r.n, adapt) {
        Ok(a) => a,
        Err(g) => return Some(g),
    };
    let two = r.add(r.one, r.one);
    let t = small(r, a * a + 2);
    let mut chain = [0u128; 7];
    chain[0] = odd_endpoint::<FULL>(r, t, two);
    for i in 1..chain.len() {
        chain[i] = sub(r.n, r.mul::<FULL>(chain[i - 1], chain[i - 1]), two);
    }
    let last = chain[6];
    let delta = last.abs_diff(two);
    if !signed {
        return proper(r.n, gcd_odd(r.n, delta));
    }
    // Every earlier signed endpoint divides the final V_{2M}-2 polynomial.
    let plus = r.add(last, two);
    let d = gcd_odd(r.n, r.mul::<FULL>(delta, plus));
    if let Some(f) = proper(r.n, d) {
        return Some(f);
    }
    if d == r.n {
        for x in chain {
            for value in [x.abs_diff(two), r.add(x, two)] {
                if let Some(f) = proper(r.n, gcd_odd(r.n, value)) {
                    return Some(f);
                }
            }
        }
    }
    if wheel {
        grid::<FULL>(r, last, two)
    } else {
        None
    }
}

/// The output region holds 33 bytes. Both input strings are NUL-terminated.
#[no_mangle]
pub unsafe extern "C" fn cross_probe(
    stage: *const c_char,
    n_hex: *const c_char,
    out: *mut c_char,
) -> i32 {
    if stage.is_null() || n_hex.is_null() || out.is_null() {
        return -1;
    }
    *out = 0;
    let (adapt, signed, wheel) = match CStr::from_ptr(stage).to_bytes() {
        b"negfixed" => (false, true, false),
        b"negjac" => (true, true, false),
        b"negplain" => (true, false, false),
        b"negfixedwheel" => (false, true, true),
        b"negwheel" => (true, true, true),
        _ => return -1,
    };
    let digits = CStr::from_ptr(n_hex).to_bytes();
    if digits.len() > 32 || digits.is_empty() || !digits.iter().all(u8::is_ascii_hexdigit) {
        return -1;
    }
    let n = u128::from_str_radix(std::str::from_utf8_unchecked(digits), 16).unwrap();
    if n < 2 {
        return -1;
    }
    let f = if n % 2 == 0 {
        proper(n, 2)
    } else if n >> 127 == 0 {
        attempt::<false>(&Ring::new(n), adapt, signed, wheel)
    } else {
        attempt::<true>(&Ring::new(n), adapt, signed, wheel)
    };
    let Some(mut f) = f else {
        return 0;
    };
    let len = f.ilog2() as usize / 4 + 1;
    *out.add(len) = 0;
    for i in (0..len).rev() {
        *out.add(i) = b"0123456789abcdef"[(f & 15) as usize] as c_char;
        f >>= 4;
    }
    1
}
