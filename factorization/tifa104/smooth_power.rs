// Extra prime factors for three squarings modulo odd integers below 2^64.
#[inline]
fn extra(p: u32) -> u64 {
    let p = u64::from(p);
    match p {
        3 => p.pow(4),
        5 => p.pow(3),
        7..=13 => p.pow(2),
        14..=138 => p,
        _ => 1,
    }
}

// Input is the increasing list of distinct primes in TIFA's factor base.
// Group products in a word before passing them to GMP.
#[no_mangle]
pub unsafe extern "C" fn tifa_smooth_power_extra(
    primes: *const u32, len: usize, output: *mut u32, capacity: usize,
) -> usize {
    let mut acc = 1u32;
    let mut used = 0;
    for &p in std::slice::from_raw_parts(primes, len) {
        if p > 138 {
            break;
        }
        let scale = extra(p) as u32;
        if let Some(value) = acc.checked_mul(scale) {
            acc = value;
        } else {
            if used == capacity { return usize::MAX; }
            output.add(used).write(acc);
            used += 1;
            acc = scale;
        }
    }
    if acc > 1 {
        if used == capacity { return usize::MAX; }
        output.add(used).write(acc);
        used += 1;
    }
    used
}

#[cfg(test)]
mod tests {
    use super::extra;

    #[test]
    fn minimal_sufficient_degree() {
        for p in 3..=1000u32 {
            if (2..p).any(|a| p % a == 0) { continue; }
            let mut value = u64::from(p);
            let mut degree = 1u32;
            while let Some(next) = value.checked_mul(u64::from(p)) {
                value = next;
                degree += 1;
            }
            assert_eq!(extra(p), u64::from(p).pow(degree.div_ceil(8)-1));
        }
    }
}
