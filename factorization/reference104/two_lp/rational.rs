//! A short generalized Fermat search on already classified, rough SIQS cofactors.
//! A miss delegates to the native splitter. Every hit divides the original cofactor.

const fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        let remainder = a % b;
        a = b;
        b = remainder;
    }
    a
}

const fn make_masks() -> [u32; 33] {
    let mut masks = [0; 33];
    let mut bound = 1;
    while bound <= 32 {
        let mut u = 1;
        while u <= 32 {
            let mut v = 1;
            while v <= u && u * v <= 32 {
                if gcd(u as u64, v as u64) == 1 && u <= bound * v {
                    masks[bound] |= 1u32 << (u * v - 1);
                }
                v += 1;
            }
            u += 1;
        }
        bound += 1;
    }
    masks
}
const MASKS: [u32; 33] = make_masks();

const fn qr64() -> u64 {
    let mut mask = 0;
    let mut i = 0;
    while i < 64 {
        mask |= 1 << ((i * i) % 64);
        i += 1;
    }
    mask
}
const SQUARES: u64 = qr64();

// The caller bounds the operand below 2^52. The integer corrections make
// this exact, also when the hardware root rounds to an adjacent integer.
fn isqrt(n: u64) -> u64 {
    let root = (n as f64).sqrt() as u64;
    if root * root > n {
        root - 1
    } else if (root + 1) * (root + 1) <= n {
        root + 1
    } else {
        root
    }
}

#[no_mangle]
pub extern "C" fn rational_split(n: u64, factor_base_max: u32) -> u64 {
    if n < 9 || n >= (1 << 45) || n % 2 == 0 || factor_base_max < 2 {
        return 0;
    }
    // For n=pq with P<p<=q, q/p < n/P². One unit of slack includes
    // rational slopes just beyond that boundary. Capping only limits work.
    let p = u64::from(factor_base_max);
    let ratio_limit = (n / (p * p) + 2).min(32) as usize;
    let mut active = MASKS[ratio_limit];
    while active != 0 {
        let k = u64::from(active.trailing_zeros()) + 1;
        active &= active - 1;
        let target = 4 * k * n;
        let root = isqrt(target);
        let mut x = root + u64::from(root * root < target);
        // Odd coprime u,v give up+vq = 1+uvn (mod 4).
        // If k is even and u,v are coprime, up+vq is odd.
        let (step, residue) = if k % 2 == 1 { (4, (1 + k * n) & 3) } else { (2, 1) };
        x += residue.wrapping_sub(x) & (step - 1);
        let mut difference = x * x - target;
        for _ in 0..4 {
            if SQUARES & (1 << (difference & 63)) != 0 {
                let y = isqrt(difference);
                if y * y == difference {
                    let f = gcd(n, x - y);
                    if f > 1 && f < n {
                        return f;
                    }
                }
            }
            difference += 2 * step * x + step * step;
            x += step;
        }
    }
    0
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn integer_square_root_boundaries() {
        for r in [1,2,63,65535,(1<<24)-1,(1<<26)-1] {
            assert_eq!(isqrt(r*r),r);
            assert_eq!(isqrt(r*r-1),r-1);
            if r > 1 { assert_eq!(isqrt(r*r+1),r); }
        }
    }

    #[test]
    fn exact_divisibility_and_balance() {
        for n in (9..100001).step_by(2) {
            let f = rational_split(n, 41);
            assert!(f == 0 || (f > 1 && f < n && n % f == 0));
        }
        // A non-unit slope. With u/v = 3 near the true q/p, 4*3*n
        // is just sixteen below (3*p+q)^2.
        let n = 1009 * 3023;
        let f = rational_split(n, 997);
        assert!(f == 1009 || f == 3023);
        assert_eq!(rational_split(9973,79),0);
    }
}
