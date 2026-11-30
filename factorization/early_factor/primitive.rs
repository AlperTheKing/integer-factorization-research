//! A finite order-search cover using one point per primitive integer ray.
use super::*;
const K: usize = 32;
const U: usize = 2112;
// The minimum exponent certified for the fixed 201-pair table is their product.
const SHORT65_PRIME_POWERS: &[usize] = &[256,27,125,7,121,169,17,19,23,29,31,37,43];
fn gcd(mut a: usize, mut b: usize) -> usize {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn prime(n: usize) -> bool {
    n >= 2 && (2..).take_while(|d| d * d <= n).all(|d| n % d != 0)
}

#[derive(Clone, Copy)]
struct Point {
    i: usize,
    j: usize,
    ray_i: usize,
    ray_j: usize,
}
struct Mask {
    pairs: Vec<Point>,
    promotion: Z,
}
pub struct Plan {
    first: Z,
    mode: u32,
    mask: Mask,
}
fn mask(which: u32) -> Mask {
    let mut promotion = Z::word(1);
    if which == 1 || which == 2 {
        for d in 1..=K {
            let m = if which == 2 {
                d >> d.trailing_zeros()
            } else {
                d
            };
            let out = promotion.m();
            unsafe {
                __gmpz_lcm_ui(out, out, m as c_ulong);
            }
        }
    }
    if which == 3 || which == 4 {
        for p in (2..=U.isqrt()).filter(|&d| prime(d)) {
            let mut power = p;
            while power <= U / p {
                power *= p;
            }
            let out = promotion.m();
            unsafe {
                __gmpz_lcm_ui(out, out, power as c_ulong);
            }
        }
    }
    if which == 5 {
        for &power in SHORT65_PRIME_POWERS {
            let out = promotion.m();
            unsafe { __gmpz_lcm_ui(out, out, power as c_ulong); }
        }
    }
    if which == 4 || which == 5 {
        let pairs = super::matching::PRIME_PAIRS
            .iter()
            .map(|&(i, j)| Point {
                i,
                j,
                ray_i: i,
                ray_j: j,
            })
            .collect();
        return Mask { pairs, promotion };
    }
    let mut pairs = Vec::new();
    for i in 0..=K {
        for j in 0..=K {
            if i == 0 && j == 0 {
                continue;
            }
            if (which == 1 || which == 2) && gcd(i, j) != 1 {
                continue;
            }
            if which == 3 {
                let keep = [(65 * i).abs_diff(j), 65 * i + j]
                    .iter()
                    .any(|&d| d > U.isqrt() && prime(d));
                if !keep && (i, j) != (0, 1) {
                    continue;
                }
            }
            let dmax = K / i.max(j);
            let scale = if which == 2 {
                1usize << dmax.ilog2()
            } else {
                1
            };
            pairs.push(Point {
                i: i * scale,
                j: j * scale,
                ray_i: i,
                ray_j: j,
            });
        }
    }
    Mask { pairs, promotion }
}
fn mask_id(mode: u32) -> u32 {
    if mode >= 8 {
        mode - 4
    } else {
        (mode - 1) / 2
    }
}
#[no_mangle]
pub extern "C" fn primitive_setup(mode: u32) -> *mut Plan {
    if !(1..=9).contains(&mode) {
        return std::ptr::null_mut();
    }
    let ex = unsafe { Box::from_raw(stride_setup()) };
    Box::into_raw(Box::new(Plan {
        first: ex.exponent,
        mode,
        mask: mask(mask_id(mode)),
    }))
}
#[no_mangle]
pub unsafe extern "C" fn primitive_clear(p: *mut Plan) {
    if !p.is_null() {
        drop(Box::from_raw(p));
    }
}
struct Table {
    small: Vec<Z>,
    large: Vec<Z>,
}
impl Table {
    unsafe fn new(g: &Z, s: &Z, n: *const Raw) -> Self {
        let small = traces(&Z::trace(g, n), n);
        let mut gs = Z::word(0);
        __gmpz_powm(gs.m(), g.p(), s.p(), n);
        let large = traces(&Z::trace(&gs, n), n);
        Self { small, large }
    }
    unsafe fn delta(&self, to: &mut Z, i: usize, j: usize) {
        __gmpz_sub(to.m(), self.large[i].p(), self.small[j].p());
    }
}
// 0 = all units, 1 = proper divisor, 2 = saturation.
unsafe fn classify_gcd(out: *mut Raw, value: &Z, n: *const Raw) -> u32 {
    __gmpz_gcd(out, value.p(), n);
    if __gmpz_cmp_ui(out, 1) == 0 {
        0
    } else if __gmpz_cmp(out, n) == 0 {
        2
    } else {
        1
    }
}

// Mode 1/2 dense, 3/4 primitive, 5/6 odd promotion and scaled rays,
// 7, 8 and 9 use the fixed interval with direct, paired, and short-promotion paired covers.
#[no_mangle]
pub unsafe extern "C" fn primitive_factor(
    plan: *const Plan,
    n: *const Raw,
    mode: u32,
    out: *mut Raw,
    examined_on_rescue: *mut usize,
) -> bool {
    if !examined_on_rescue.is_null() {
        *examined_on_rescue = 0;
    }
    if plan.is_null()
        || n.is_null()
        || out.is_null()
        || !(1..=9).contains(&mode)
        || __gmpz_cmp_ui(n, 3) <= 0
        || __gmpz_tstbit(n, 0) == 0
    {
        return false;
    }
    let plan = &*plan;
    if plan.mode != mode {
        return false;
    }
    let which = mask_id(mode);
    let mask = &plan.mask;
    let mut stride = Z::word(65);
    if mode <= 6 && mode % 2 == 0 {
        __gmpz_set(stride.m(), n);
    }
    let mut h = Z::word(2);
    let v = h.m();
    __gmpz_powm(v, v, plan.first.p(), n);
    if __gmpz_cmp_ui(v, 1) == 0 {
        return false;
    }
    let mut promoted = Z::word(0);
    if which == 0 {
        __gmpz_set(promoted.m(), h.p())
    } else {
        __gmpz_powm(promoted.m(), h.p(), mask.promotion.p(), n);
    }
    let table = Table::new(&promoted, &stride, n);
    let mut tmp = Z::word(0);
    let mut product = Z::word(1);
    let pp = product.m();
    for (k, point) in mask.pairs.iter().enumerate() {
        table.delta(&mut tmp, point.i, point.j);
        __gmpz_mul(pp, pp, tmp.p());
        if k % 4 == 3 {
            __gmpz_mod(pp, pp, n);
        }
    }
    match classify_gcd(out, &product, n) {
        0 => return false,
        1 => return true,
        _ => {}
    }
    let mut unresolved = Vec::new();
    for point in &mask.pairs {
        table.delta(&mut tmp, point.i, point.j);
        match classify_gcd(out, &tmp, n) {
            1 => return true,
            2 => unresolved.push(*point),
            _ => {}
        }
    }
    if which == 0 {
        return false;
    }
    let original = Table::new(&h, &stride, n);
    if which >= 3 {
        // This cover maps many integer degrees to one prime, including 1.
        for i in 0..=K {
            for j in 0..=K {
                if i == 0 && j == 0 {
                    continue;
                }
                if !examined_on_rescue.is_null() {
                    *examined_on_rescue += 1;
                }
                original.delta(&mut tmp, i, j);
                if classify_gcd(out, &tmp, n) == 1 {
                    return true;
                }
            }
        }
    } else {
        for ray in unresolved {
            let dmax = K / ray.ray_i.max(ray.ray_j);
            for d in 1..=dmax {
                if !examined_on_rescue.is_null() {
                    *examined_on_rescue += 1;
                }
                original.delta(&mut tmp, d * ray.ray_i, d * ray.ray_j);
                if classify_gcd(out, &tmp, n) == 1 {
                    return true;
                }
            }
        }
    }
    false
}
