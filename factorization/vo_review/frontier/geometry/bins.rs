//! Two forward differences for 64 equally spaced actual quadratic norms.
fn credit(q: u128, cut: u128, cap: u32) -> u32 {
    if q == 0 { return cap; }
    if q > cut { return 0; }
    let shift = q.leading_zeros() - cut.leading_zeros();
    (shift + u32::from(q <= (cut >> shift))).min(cap)
}

#[no_mangle]
pub unsafe extern "C" fn geometry_bins(
    out: *mut u8, a: *const u128, b: *const i128, c: *const i128, m: u32,
    cut: *const u128, base: i32, cap: u32,
) {
    // The checked experiment has W=2M=10,240 and M is divisible by 64.
    let h = i128::from(2 * m / 64);
    let x0 = -i128::from(m) + h / 2;
    let a2 = 2 * (*a as i128);
    let b2 = 2 * *b;
    let mut value = x0 * (a2 * x0 + b2) + *c;
    let mut diff = h * (a2 * (2 * x0 + h) + b2);
    let second = 2 * a2 * h * h;
    let cut = *cut;
    for dest in std::slice::from_raw_parts_mut(out, 64) {
        let shift = credit(value.unsigned_abs(), cut, cap);
        *dest = (base + shift as i32).clamp(2, 118) as u8;
        value += diff;
        diff += second;
    }
}

// Flag only midpoints whose credit can cross a threshold under a family sign flip.
#[no_mangle]
pub unsafe extern "C" fn geometry_family_mask(
    a: *const u128, b0: *const i128, c0: *const i128, bj: *const i128, count: u32,
    m: u32, cut: *const u128, cap: u32,
) -> u64 {
    let a2 = 2 * *a;
    let total: u128 = std::slice::from_raw_parts(bj, count as usize)
        .iter().map(|v| v.unsigned_abs()).sum();
    let span = total + (*b0).unsigned_abs();
    let curvature = span.div_ceil(a2);
    let h = i128::from(2*m/64);
    let mut mask = 0u64;
    for i in 0..64 {
        let x = -i128::from(m) + h/2 + i128::from(i)*h;
        let q = (x*((a2 as i128)*x+2* *b0)+*c0).unsigned_abs();
        let change = span * (2*x.unsigned_abs()+curvature);
        if credit(q.saturating_sub(change), *cut, cap) != credit(q+change, *cut, cap) {
            mask |= 1u64 << i;
        }
    }
    mask
}

#[no_mangle]
pub unsafe extern "C" fn geometry_update(
    out: *mut u8, a: *const u128, b: *const i128, c: *const i128, m: u32,
    cut: *const u128, base: i32, cap: u32, mut mask: u64,
) {
    let h = i128::from(2*m/64);
    while mask != 0 {
        let i = mask.trailing_zeros();
        mask &= mask-1;
        let x = -i128::from(m)+h/2+i128::from(i)*h;
        let q = (x*(2*(*a as i128)*x+2* *b)+*c).unsigned_abs();
        *out.add(i as usize) = (base+credit(q,*cut,cap) as i32).clamp(2,118) as u8;
    }
}

#[cfg(test)]
mod tests {
    use super::credit;

    #[test]
    fn thresholds() {
        for cap in [4, 7] {
            for cut in [1u128, 5, 44, 25000, (1u128 << 110) + 91, u128::MAX >> 1] {
                for j in 0..=cap {
                    let p = cut >> j;
                    for q in [p.saturating_sub(1), p, p+1, 0, cut+1] {
                        let naive=(0..cap).filter(|s| q <= cut >> s).count() as u32;
                        assert_eq!(credit(q,cut,cap), naive);
                    }
                }
            }
        }
    }
}
