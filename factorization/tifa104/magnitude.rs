//! Piecewise magnitude thresholds for a single SIQS half interval.
#![cfg_attr(not(test), no_std)]

const WIDTH: usize = 512;

fn adjustment(a: f64, b: f64, c: f64, x: f64, scale: f64) -> i32 {
    let value = ((a * x + 2.0 * b) * x + c).abs() * scale;
    // scale contains sqrt(2), so the IEEE-754 exponent rounds log2 of the
    // original ratio to the nearest integer; zero saturates at -3.
    let exponent = ((value.to_bits() >> 52) & 0x7ff) as i32 - 1023;
    exponent.clamp(-3, 3)
}

/// Caller provides an initialized writable sieve when clean != 0 and an
/// allocated writable sieve otherwise. Scanning restores the uniform base.
#[no_mangle]
pub unsafe extern "C" fn tifa_magnitude_init(
    data: *mut u8,
    length: u32,
    threshold: u32,
    clean: u32,
    negative: u32,
    q2: u32,
    a: f64,
    b: f64,
    c: f64,
) {
    let scale = (1.5 * core::f64::consts::SQRT_2) / c.abs();
    let data = core::slice::from_raw_parts_mut(data, length as usize);
    let stride = if q2 == 0 { 1.0 } else { 2.0 };
    let mut start = 0;
    for block in data.chunks_mut(WIDTH) {
        let mid = start as f64 + (block.len() - 1) as f64 * 0.5;
        let x = if negative == 0 { mid } else { -mid - 1.0 };
        let delta = if c == 0.0 {
            0
        } else {
            adjustment(a, b, c, stride * x, scale)
        };
        if clean == 0 || delta != 0 {
            block.fill((threshold as i32 + delta).clamp(0, 127) as u8);
        }
        start += block.len();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn integer_exponent_matches_explicit_logarithm() {
        for x in -2000..2000 {
            let (a, b, c) = (15.0, -71.0, -12_356_898.0f64);
            let y = f64::from(x);
            let ratio = ((a * y + 2.0 * b) * y + c).abs() / (2.0 * c.abs() / 3.0);
            assert_eq!(
                adjustment(a, b, c, y, 1.5 * core::f64::consts::SQRT_2 / c.abs()),
                ratio.log2().round().clamp(-3.0, 3.0) as i32
            );
        }
    }
    #[test]
    fn sign_stride_tail_and_clean_buffer() {
        for n in [1, 511, 512, 513, 1025, 3517] {
            for negative in [0, 1] {
                for q2 in [0, 1] {
                    for clean in [0, 1] {
                        let mut data = vec![if clean == 1 { 33 } else { 222 }; n + 9];
                        let saved = data[n..].to_vec();
                        unsafe {
                            tifa_magnitude_init(
                                data.as_mut_ptr(),
                                n as u32,
                                33,
                                clean,
                                negative,
                                q2,
                                2.0,
                                257.0,
                                -3_865_340.0,
                            )
                        };
                        for (i, &byte) in data[..n].iter().enumerate() {
                            let lo = i / WIDTH * WIDTH;
                            let hi = (lo + WIDTH).min(n) - 1;
                            let mut x = (lo + hi) as f64 * 0.5;
                            if negative != 0 {
                                x = -1.0 - x;
                            }
                            if q2 != 0 {
                                x *= 2.0;
                            }
                            let value = ((2.0 * x + 514.0) * x - 3_865_340.0).abs();
                            let delta = (value / (2.0 * 3_865_340.0 / 3.0))
                                .log2()
                                .round()
                                .clamp(-3.0, 3.0);
                            assert_eq!(byte, (33.0 + delta) as u8);
                        }
                        assert_eq!(&data[n..], saved.as_slice());
                    }
                }
            }
        }
    }
}
