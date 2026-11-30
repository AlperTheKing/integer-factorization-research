// Candidate discriminants kN are both congruent to one modulo eight.
use std::ffi::{c_char, CStr};

fn multiplier(n: u128, policy: u32) -> i32 {
    let positive = (n & 7) as i32;
    let negative = positive - 8;
    match policy {
        0 | 1 => positive,
        2 => negative,
        3 => {
            let score = |k: i32| {
                // Log of the geometric mean on the continuous optimum interval.
                let geometry = if k > 0 {
                    -1.1103882341586737
                } else {
                    0.015267012177216266
                };
                let mut cost = 0.5 * f64::from(k.abs()).ln() + geometry;
                for prime in PRIMES.iter().take_while(|v| v.p <= 61) {
                    let p = prime.p;
                    let value =
                        (k as i128 * (n % u128::from(p)) as i128).rem_euclid(i128::from(p)) as u32;
                    let expectation = if value == 0 {
                        1.0 / f64::from(p)
                    } else if powmod(value, (p - 1) / 2, p) == 1 {
                        2.0 / f64::from(p - 1)
                    } else {
                        0.0
                    };
                    cost -= expectation * f64::from(p).ln();
                }
                cost
            };
            if score(negative) < score(positive) {
                negative
            } else {
                positive
            }
        }
        _ => unreachable!(),
    }
}

#[no_mangle]
pub extern "C" fn signed_choice(low: u64, high: u64, policy: u32) -> i32 {
    let n = u128::from(low) | (u128::from(high) << 64);
    multiplier(n, policy)
}

#[no_mangle]
pub unsafe extern "C" fn cross_probe(
    stage: *const c_char,
    text: *const c_char,
    dest: *mut c_char,
) -> i32 {
    if stage.is_null() || text.is_null() || dest.is_null() {
        return -1;
    }
    let mode = match CStr::from_ptr(stage).to_bytes() {
        b"negoriginal" => 0,
        b"negpositive" => 1,
        b"negnegative" => 2,
        b"negchoice" => 3,
        _ => return -1,
    };
    let Ok(input) = CStr::from_ptr(text).to_str() else {
        return -1;
    };
    let Ok(n) = u128::from_str_radix(input, 16) else {
        return -1;
    };
    let g = signed_factor(n as u64, (n >> 64) as u64, mode);
    if g == 0 {
        return 0;
    }
    if !(1 < u128::from(g) && u128::from(g) < n && n % u128::from(g) == 0) {
        return -1;
    }
    let out = format!("{g:x}");
    std::ptr::copy_nonoverlapping(out.as_ptr(), dest.cast::<u8>(), out.len());
    *dest.add(out.len()) = 0;
    1
}
