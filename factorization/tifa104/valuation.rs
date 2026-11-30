//! Periodic threshold correction for the native SIQS polynomial sampled at 2x.
const PERIOD: usize = 576;

fn polynomial(a: u32, b: u32, c: u32, x: usize) -> u32 {
    let y = 2 * x as u32;
    (a * y + 2 * b) * y + c
}

fn make_period(a: u32, b: u32, c: u32, threshold: u32, offset: i32) -> [u8; PERIOD] {
    // Q(2(x+64)) = Q(2x) mod 256. The odd-prime period is 9.
    let two: [u8; 64] = std::array::from_fn(|x| {
        let v = polynomial(a & 255, b & 255, c & 255, x);
        v.trailing_zeros().min(8).saturating_sub(3) as u8
    });
    let three: [u8; 9] = std::array::from_fn(|x| {
        match polynomial(a % 9, b % 9, c % 9, x) % 9 {
            0 => 3, 3 | 6 => 2, _ => 0
        }
    });
    let sum = 9 * two.iter().map(|&v| u32::from(v)).sum::<u32>()
        + 64 * three.iter().map(|&v| u32::from(v)).sum::<u32>();
    let center = ((sum + 288) / 576) as i32;
    std::array::from_fn(|x| {
        (threshold as i32 + center + offset - i32::from(two[x % 64])
            - i32::from(three[x % 9])).clamp(1, 126) as u8
    })
}

/// C supplies width writable bytes, coefficients reduced modulo 2304, and
/// a native threshold below 128. The negative half samples -1, -2, ... .
#[no_mangle]
pub unsafe extern "C" fn tifa_valuation_init(
    data: *mut u8, width: u32, a: u32, b: u32, c: u32,
    threshold: u32, negative: u32, offset: i32
) {
    let mut period = make_period(a, b, c, threshold, offset);
    if negative != 0 { period.reverse(); }
    let out = std::slice::from_raw_parts_mut(data, width as usize);
    for chunk in out.chunks_mut(PERIOD) {
        chunk.copy_from_slice(&period[..chunk.len()]);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn exact(a: i64, b: i64, c: i64, x: i64) -> i32 {
        let q = (4*a*x*x + 4*b*x + c).unsigned_abs();
        let v2 = (0..8).take_while(|k| q % (2 << k) == 0).count() as i32;
        let v3 = if q % 9 == 0 { 3 } else if q % 3 == 0 { 2 } else { 0 };
        (v2 - 3).max(0) + v3
    }

    #[test]
    fn signed_halves_match_unreduced_polynomial() {
        for j in 0..48i64 {
            let (a,b,c) = (101+2*j, 9999-408*j, 8*(5237*j-89099));
            let center = ((0..PERIOD as i64).map(|x| exact(a,b,c,x)).sum::<i32>() + 288) / 576;
            for side in 0..=1 {
                let mut got = [0; 1201];
                unsafe { tifa_valuation_init(got.as_mut_ptr(), got.len() as u32,
                    a.rem_euclid(2304) as u32, b.rem_euclid(2304) as u32,
                    c.rem_euclid(2304) as u32, 35, side, 0); }
                for (i, &byte) in got.iter().enumerate() {
                    let x = if side == 0 { i as i64 } else { -1-i as i64 };
                    assert_eq!(i32::from(byte), 35 + center - exact(a,b,c,x));
                }
            }
        }
    }
}
