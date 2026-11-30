//! Initial SIQS roots from reciprocal columns of the selected coefficient primes.
//! Each polynomial generator owns its input-dependent cache.
use std::mem::MaybeUninit;
use std::ptr;
use std::slice;

#[derive(Clone, Copy)]
struct Modulus {
    p: u32,
    reciprocal: u64,
}

impl Modulus {
    fn new(p: u32) -> Self {
        Self {
            p,
            reciprocal: u64::MAX / u64::from(p),
        }
    }

    #[inline(always)]
    fn reduce(self, value: u64) -> u32 {
        // All moduli used here are odd, so reciprocal = floor(2^64/p).
        let quotient = ((u128::from(value) * u128::from(self.reciprocal)) >> 64) as u64;
        let r = value - quotient * u64::from(self.p);
        if r >= u64::from(self.p) {
            (r - u64::from(self.p)) as u32
        } else {
            r as u32
        }
    }

    fn inverse(self, mut base: u32) -> u32 {
        let mut power = self.p - 2;
        let mut product = 1;
        while power > 0 {
            if power & 1 != 0 {
                product = self.reduce(u64::from(product) * u64::from(base));
            }
            base = self.reduce(u64::from(base) * u64::from(base));
            power >>= 1;
        }
        product
    }
}

struct Column {
    selected: usize,
    last_used: u64,
    inverses: Vec<u32>,
}

struct Tables {
    moduli: Vec<Modulus>,
    square_roots: Vec<u32>,
    columns: Vec<Column>,
    capacity: usize,
    slot_of: Vec<usize>,
    visits: u64,
    misses: u64,
    product: Vec<u32>,
    sum: Vec<u64>,
}

// Convert all ell^-1 mod p to p^-1 mod ell by exact division. The quotient
// fits u32, so multiplication by p^-1 modulo 2^32 recovers it exactly.
fn fill_column(moduli: &[Modulus], index: usize, values: &mut [u32]) {
    let fixed = moduli[index];
    let mut inverse_word = 1u32;
    for _ in 0..5 {
        inverse_word =
            inverse_word.wrapping_mul(2u32.wrapping_sub(fixed.p.wrapping_mul(inverse_word)));
    }
    let mut product = 1;
    for j in 1..moduli.len() {
        if j == index {
            values[j] = 0;
            continue;
        }
        values[j] = product;
        product = fixed.reduce(u64::from(product) * u64::from(moduli[j].p));
    }
    let mut suffix_inverse = fixed.inverse(product);
    for j in (1..moduli.len()).rev() {
        if j == index {
            continue;
        }
        let ell = moduli[j].p;
        let v = fixed.reduce(u64::from(suffix_inverse) * u64::from(values[j]));
        suffix_inverse = fixed.reduce(u64::from(suffix_inverse) * u64::from(ell));
        let numerator = (fixed.p - v).wrapping_mul(ell).wrapping_add(1);
        values[j] = numerator.wrapping_mul(inverse_word);
    }
}

impl Tables {
    fn new(primes: &[u32], roots: &[u32], capacity: usize) -> Option<Self> {
        if primes.first() != Some(&2)
            || roots.len() != primes.len()
            || !(16..=128).contains(&capacity)
            || primes.last()? >= &(1 << 22)
            || primes.windows(2).any(|w| w[0] >= w[1] || w[1] % 2 == 0)
            || roots.iter().zip(primes).any(|(r, p)| r >= p)
        {
            return None;
        }
        Some(Self {
            moduli: primes.iter().copied().map(Modulus::new).collect(),
            square_roots: roots.to_vec(),
            columns: Vec::with_capacity(capacity),
            capacity,
            slot_of: vec![usize::MAX; primes.len()],
            visits: 0,
            misses: 0,
            product: vec![0; primes.len()],
            sum: vec![0; primes.len()],
        })
    }

    fn column(&mut self, index: usize) -> usize {
        self.visits += 1;
        let mut slot = self.slot_of[index];
        if slot == usize::MAX {
            self.misses += 1;
            if self.columns.len() < self.capacity {
                slot = self.columns.len();
                self.columns.push(Column {
                    selected: index,
                    last_used: 0,
                    inverses: vec![0; self.moduli.len()],
                });
            } else {
                slot = self
                    .columns
                    .iter()
                    .enumerate()
                    .min_by_key(|(_, c)| c.last_used)
                    .unwrap()
                    .0;
                self.slot_of[self.columns[slot].selected] = usize::MAX;
                self.columns[slot].selected = index;
            }
            fill_column(&self.moduli, index, &mut self.columns[slot].inverses);
            self.slot_of[index] = slot;
        }
        self.columns[slot].last_used = self.visits;
        slot
    }

    fn fill(
        &mut self,
        d: u32,
        m: u32,
        indices: &[u32],
        gammas: &[u32],
        delta: u32,
        left: &mut [MaybeUninit<u32>],
        right: &mut [MaybeUninit<u32>],
        corrections: &mut [MaybeUninit<u32>],
    ) -> bool {
        let n = self.moduli.len();
        for (i, &id) in indices.iter().enumerate() {
            let j = id as usize;
            if j == 0
                || j >= n
                || indices[..i].contains(&id)
                || gammas[i] == 0
                || gammas[i] > self.moduli[j].p / 2
            {
                return false;
            }
        }
        for (i, (&id, &gamma)) in indices.iter().zip(gammas).enumerate() {
            let slot = self.column(id as usize);
            let u = &self.columns[slot].inverses;
            let has_correction = i + 1 < indices.len();
            let row = if has_correction {
                &mut corrections[i * n..(i + 1) * n]
            } else {
                &mut [][..]
            };
            for j in 1..n {
                let modulus = self.moduli[j];
                let term = u64::from(gamma) * u64::from(u[j]);
                if i == 0 {
                    self.product[j] = u[j];
                    self.sum[j] = term + u64::from(delta);
                } else {
                    self.product[j] = modulus.reduce(u64::from(self.product[j]) * u64::from(u[j]));
                    self.sum[j] += term;
                }
                if has_correction {
                    row[j].write(modulus.reduce(term * u64::from(3 - d)));
                }
            }
        }
        for j in 1..n {
            let modulus = self.moduli[j];
            if self.product[j] == 0 {
                continue;
            } // ell divides A; native handles its linear root.
            let p = modulus.p;
            let mut inv_da = self.product[j];
            let mut b_over_da = modulus.reduce(self.sum[j]);
            if d == 2 {
                inv_da = (inv_da + (inv_da & 1) * p) / 2;
                b_over_da = (b_over_da + (b_over_da & 1) * p) / 2;
            }
            let center = modulus.reduce(u64::from(m) + u64::from(p - b_over_da));
            let radius = modulus.reduce(u64::from(self.square_roots[j]) * u64::from(inv_da));
            let plus = center + radius;
            let plus = if plus >= p { plus - p } else { plus };
            let minus = if center >= radius {
                center - radius
            } else {
                center + p - radius
            };
            left[j].write(plus.min(minus));
            right[j].write(plus.max(minus));
        }
        true
    }
}

#[no_mangle]
pub unsafe extern "C" fn fy_roots_new(
    primes: *const u32,
    roots: *const u32,
    n: usize,
    capacity: u32,
) -> *mut std::ffi::c_void {
    if primes.is_null() || roots.is_null() || !(2..=16384).contains(&n) {
        return ptr::null_mut();
    }
    let primes = unsafe { slice::from_raw_parts(primes, n) };
    let roots = unsafe { slice::from_raw_parts(roots, n) };
    Tables::new(primes, roots, capacity as usize).map_or(ptr::null_mut(), |tables| {
        Box::into_raw(Box::new(tables)).cast()
    })
}

#[no_mangle]
pub unsafe extern "C" fn fy_roots_fill(
    state: *mut std::ffi::c_void,
    d: u32,
    m: u32,
    indices: *const u32,
    gammas: *const u32,
    q: u32,
    delta: u32,
    r1: *mut u32,
    r2: *mut u32,
    corr: *mut u32,
) -> i32 {
    if state.is_null()
        || indices.is_null()
        || gammas.is_null()
        || r1.is_null()
        || r2.is_null()
        || corr.is_null()
        || !(2..=16).contains(&q)
        || !(1..=2).contains(&d)
        || delta >= d
    {
        return 0;
    }
    let tables = unsafe { &mut *state.cast::<Tables>() };
    let n = tables.moduli.len();
    let q = q as usize;
    let ok = unsafe {
        tables.fill(
            d,
            m,
            slice::from_raw_parts(indices, q),
            slice::from_raw_parts(gammas, q),
            delta,
            slice::from_raw_parts_mut(r1.cast::<MaybeUninit<u32>>(), n),
            slice::from_raw_parts_mut(r2.cast::<MaybeUninit<u32>>(), n),
            slice::from_raw_parts_mut(corr.cast::<MaybeUninit<u32>>(), (q - 1) * n),
        )
    };
    i32::from(ok)
}

#[no_mangle]
pub unsafe extern "C" fn fy_roots_stats(
    state: *const std::ffi::c_void,
    hits: *mut u64,
    misses: *mut u64,
) {
    if !state.is_null() && !hits.is_null() && !misses.is_null() {
        let s = unsafe { &*state.cast::<Tables>() };
        unsafe {
            *hits = s.visits - s.misses;
            *misses = s.misses;
        }
    }
}

#[no_mangle]
pub unsafe extern "C" fn fy_roots_free(state: *mut std::ffi::c_void) {
    if !state.is_null() {
        unsafe {
            drop(Box::from_raw(state.cast::<Tables>()));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reduction_including_extreme_words() {
        for p in [3, 5, 7, 101, 65537, 4194301] {
            let m = Modulus::new(p);
            for v in [
                0,
                1,
                u64::from(p) - 1,
                u64::from(p),
                u64::from(p) + 1,
                u64::MAX / 2,
                u64::MAX - 1,
                u64::MAX,
            ] {
                assert_eq!(u64::from(m.reduce(v)), v % u64::from(p));
            }
        }
    }

    #[test]
    fn evicted_columns_and_self_entries() {
        let primes = [
            2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79,
            65537,
        ];
        let mut t = Tables::new(&primes, &[0; 23], 16).unwrap();
        for i in (1..primes.len()).chain((1..primes.len()).rev()) {
            let slot = t.column(i);
            assert_eq!(t.columns[slot].selected, i);
            let values = &t.columns[slot].inverses;
            for j in 1..primes.len() {
                if i == j {
                    assert_eq!(values[j], 0);
                } else {
                    assert!(values[j] < primes[j]);
                    assert_eq!(
                        u64::from(values[j]) * u64::from(primes[i]) % u64::from(primes[j]),
                        1
                    );
                }
            }
        }
        assert_eq!(t.visits, 44);
        assert_eq!(t.misses, 28);
    }

    #[test]
    fn ordinary_roots_solve_polynomial_and_gray_shift() {
        let primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37];
        let roots = [1; 12]; // D = 1, and all selected gammas below give B^2 = 1 mod A.
        let indices = [2, 3, 4];
        let selected = [5i64, 7, 11];
        let a: i64 = selected.iter().product();
        let gammas: Vec<u32> = selected
            .iter()
            .map(|&p| {
                (1..=p / 2)
                    .find(|&g| ((a / p * g).pow(2) - 1) % p == 0)
                    .unwrap() as u32
            })
            .collect();
        let h: Vec<_> = selected
            .iter()
            .zip(&gammas)
            .map(|(p, g)| a / p * i64::from(*g))
            .collect();
        let mut t = Tables::new(&primes, &roots, 16).unwrap();
        for (d, delta) in [(1u32, 0u32), (2, 0), (2, 1)] {
            let b = h.iter().sum::<i64>() + i64::from(delta) * a;
            let m = 199;
            let mut left = [MaybeUninit::new(u32::MAX); 12];
            let mut right = [MaybeUninit::new(u32::MAX); 12];
            let mut corr = [MaybeUninit::new(u32::MAX); 24];
            assert!(t.fill(d, m, &indices, &gammas, delta, &mut left, &mut right, &mut corr));
            // All cells start initialized to the sentinel above, including special and padding cells.
            let left = left.map(|x| unsafe { x.assume_init() });
            let right = right.map(|x| unsafe { x.assume_init() });
            let corr = corr.map(|x| unsafe { x.assume_init() });
            for (j, &ell) in primes.iter().enumerate() {
                if j == 0 || indices.contains(&(j as u32)) {
                    assert_eq!((left[j], right[j]), (u32::MAX, u32::MAX));
                    continue;
                }
                let p = i64::from(ell);
                let zeros = |bval: i64| -> Vec<u32> {
                    (0..ell)
                        .filter(|&x| {
                            let arg = (i64::from(d) * a * (i64::from(x) - i64::from(m)) + bval)
                                .rem_euclid(p);
                            (arg * arg - 1) % p == 0
                        })
                        .collect()
                };
                assert_eq!(zeros(b), vec![left[j], right[j]]);
                for i in 0..2 {
                    let shift = corr[i * primes.len() + j];
                    let mut shifted = [(left[j] + shift) % ell, (right[j] + shift) % ell];
                    shifted.sort();
                    assert_eq!(&zeros(b - 2 * h[i]), &shifted);
                }
            }
        }
    }
}
