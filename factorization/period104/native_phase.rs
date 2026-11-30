// The C caller passes residues modulo the period of one sieve tile (at most 2048).
#[unsafe(no_mangle)]
pub extern "C" fn tile_inverse(a: u32, period: u32) -> u32 {
    let (mut r, mut s) = (period as i32, a as i32);
    let (mut x, mut y) = (0, 1);
    while s != 0 {
        let q = r / s;
        (r, s) = (s, r - q * s);
        (x, y) = (y, x - q * y);
    }
    assert_eq!(r, 1);
    x.rem_euclid(period as i32) as u32
}

#[unsafe(no_mangle)]
pub extern "C" fn tile_phase(b: u32, initial: u32, inverse: u32, period: u32) -> u32 {
    (b + period - initial) * inverse % period
}
