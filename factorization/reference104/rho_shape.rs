//! A bounded scalar Brent walk with two-limb Montgomery arithmetic.

#[derive(Clone, Copy)]
struct Ring {
    n: u128,
    inverse: u64,
    one: u128,
}

impl Ring {
    fn new(n: u128) -> Self {
        let mut inv = 1u64;
        for _ in 0..6 {
            inv = inv.wrapping_mul(2u64.wrapping_sub((n as u64).wrapping_mul(inv)));
        }
        Self {
            n,
            inverse: inv.wrapping_neg(),
            one: n.wrapping_neg() % n,
        }
    }

    #[inline(always)]
    fn mul<const FULL: bool>(&self, x: u128, y: u128) -> u128 {
        let mut t = 0u128;
        for limb in [y as u64, (y >> 64) as u64] {
            let low = u128::from(x as u64) * u128::from(limb) + u128::from(t as u64);
            let high = (x >> 64) * u128::from(limb) + (low >> 64) + (t >> 64);
            let cancel = (low as u64).wrapping_mul(self.inverse);
            let carry =
                (u128::from(cancel) * u128::from(self.n as u64) + u128::from(low as u64)) >> 64;
            let reduction = u128::from(cancel) * (self.n >> 64) + carry;
            if FULL {
                let (value, overflow) = high.overflowing_add(reduction);
                t = if overflow || value >= self.n {
                    value.wrapping_sub(self.n)
                } else {
                    value
                };
            } else {
                // Here n < 2^127. Each quotient is strictly below 2n.
                t = high + reduction;
            }
        }
        if !FULL && t >= self.n {
            t - self.n
        } else {
            t
        }
    }

    #[inline(always)]
    fn add(&self, x: u128, y: u128) -> u128 {
        let (sum, overflow) = x.overflowing_add(y);
        if overflow || sum >= self.n {
            sum.wrapping_sub(self.n)
        } else {
            sum
        }
    }
}

#[inline]
fn gcd_odd(mut a: u128, mut b: u128) -> u128 {
    if b == 0 {
        return a;
    }
    b >>= b.trailing_zeros();
    loop {
        if a > b {
            std::mem::swap(&mut a, &mut b);
        }
        b -= a;
        if b == 0 {
            return a;
        }
        b >>= b.trailing_zeros();
    }
}

fn walk<const FULL: bool>(ring: Ring, budget: u32) -> u64 {
    let mut y = ring.add(ring.one, ring.one);
    let mut remaining = budget;
    let mut span = 1u32;
    let mut differences = [0u128; 64];
    while remaining != 0 {
        let anchor = y;
        let mut window = span.min(remaining);
        remaining -= window;
        while window != 0 {
            let take = window.min(64) as usize;
            window -= take as u32;
            let mut product = ring.one;
            for diff in &mut differences[..take] {
                y = ring.add(ring.mul::<FULL>(y, y), ring.one);
                *diff = y.abs_diff(anchor);
                product = ring.mul::<FULL>(product, *diff);
            }
            let mut divisor = gcd_odd(ring.n, product);
            if divisor == ring.n {
                // A saturated batch can contain collisions at different prime factors.
                // Test the original coordinates without paying for any new transition.
                for &diff in &differences[..take] {
                    divisor = gcd_odd(ring.n, diff);
                    if divisor > 1 && divisor < ring.n {
                        break;
                    }
                }
            }
            if divisor > 1 && divisor < ring.n {
                return divisor.min(ring.n / divisor) as u64;
            }
        }
        span = span.saturating_mul(2);
    }
    0
}

#[no_mangle]
pub extern "C" fn rho_shape_divisor(hi: u64, lo: u64, budget: u32) -> u64 {
    let n = (u128::from(hi) << 64) | u128::from(lo);
    if n < 4 || budget == 0 {
        return 0;
    }
    if n % 2 == 0 {
        return 2;
    }
    let ring = Ring::new(n);
    if n >> 127 == 0 {
        walk::<false>(ring, budget)
    } else {
        walk::<true>(ring, budget)
    }
}

#[cfg(rho_arithmetic_qa)]
#[no_mangle]
pub unsafe extern "C" fn rho_shape_math(
    nh: u64,
    nl: u64,
    xh: u64,
    xl: u64,
    yh: u64,
    yl: u64,
    out: *mut u64,
) {
    let from = |h, l| (u128::from(h) << 64) | u128::from(l);
    let (n, x, y) = (from(nh, nl), from(xh, xl), from(yh, yl));
    let r = Ring::new(n);
    let ab = if n >> 127 == 0 {
        r.mul::<false>(x, y)
    } else {
        r.mul::<true>(x, y)
    };
    for (i, w) in [ab, r.add(x, y), gcd_odd(n, x)].iter().enumerate() {
        unsafe {
            *out.add(2 * i) = (*w >> 64) as u64;
            *out.add(2 * i + 1) = *w as u64;
        }
    }
}
