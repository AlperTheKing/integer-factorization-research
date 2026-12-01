// Arithmetic on the fixed 31-prime multiplier score and the bounded factor-base prefix.
include!(env!("CHAR_TABLES"));

#[no_mangle]
pub unsafe extern "C" fn character_rank(
    mod8: u32,
    neg_allowed: i32,
    residues: *const u32,
    weights: *const f64,
    ramified: *const f64,
    base: *const f64,
    penalty: f64,
) -> i32 {
    let residues = unsafe { std::slice::from_raw_parts(residues, 31) };
    let weights = unsafe { std::slice::from_raw_parts(weights, 31) };
    let ramified = unsafe { std::slice::from_raw_parts(ramified, 31) };
    let base = unsafe { std::slice::from_raw_parts(base, 256) };
    let mut input_zero = 0;
    let mut input_nonresidue = 0;
    for (i, &r) in residues.iter().enumerate() {
        let bit = 1u32 << i;
        if r == 0 {
            input_zero |= bit;
        } else if RESIDUES[i][(r / 64) as usize] & (1_u64 << (r % 64)) == 0 {
            input_nonresidue |= bit;
        }
    }
    let mut best = 1;
    let mut best_score = f64::NEG_INFINITY;
    for &(k, k_zero, k_nonresidue) in &CANDIDATES {
        let residue = (k * mod8) & 7;
        let negative = residue == 7 && neg_allowed != 0;
        if residue != 1 && !negative {
            continue;
        }
        let zero = input_zero | k_zero;
        let nonsplit =
            input_nonresidue ^ k_nonresidue ^ if negative { MINUS_NONRESIDUE } else { 0 };
        let mut active = (!nonsplit | zero) & 0x7fff_ffff;
        let mut score = base[k as usize];
        if negative {
            score -= penalty;
        }
        while active != 0 {
            let i = active.trailing_zeros() as usize;
            score += if (zero >> i) & 1 != 0 {
                ramified[i]
            } else {
                weights[i]
            };
            active &= active - 1;
        }
        if score > best_score {
            best_score = score;
            best = if negative { -(k as i32) } else { k as i32 };
        }
    }
    best
}

#[inline]
fn mul(a: u32, b: u32, p: u32, reciprocal: u32) -> u32 {
    let v = a * b;
    let q = (u64::from(v) * u64::from(reciprocal) >> 32) as u32;
    let r = v - q * p;
    if r >= p {
        r - p
    } else {
        r
    }
}

#[inline]
fn power(mut x: u32, mut exponent: u32, p: u32, reciprocal: u32) -> u32 {
    let mut r = 1;
    while exponent != 0 {
        if exponent & 1 != 0 {
            r = mul(r, x, p, reciprocal);
        }
        exponent >>= 1;
        if exponent != 0 {
            x = mul(x, x, p, reciprocal);
        }
    }
    r
}

// The caller handles zero and filters p above the bounded table.
#[no_mangle]
pub extern "C" fn character_root(x: u32, p: u32, gi: usize, reciprocal: u32) -> u32 {
    debug_assert!(p < 16384 && gi < INITIAL_C.len() && x > 0 && x < p);
    if p & 3 == 3 {
        let r = power(x, (p + 1) / 4, p, reciprocal);
        return if mul(r, r, p, reciprocal) == x { r } else { 0 };
    }
    let mut m = (p - 1).trailing_zeros();
    let q = (p - 1) >> m;
    let h = power(x, (q - 1) / 2, p, reciprocal);
    let mut r = mul(h, x, p, reciprocal);
    let mut t = mul(h, r, p, reciprocal);
    let mut c = u32::from(INITIAL_C[gi]);
    while t != 1 {
        let mut i = 1;
        let mut a = mul(t, t, p, reciprocal);
        while i < m && a != 1 {
            a = mul(a, a, p, reciprocal);
            i += 1;
        }
        if i == m {
            return 0;
        }
        let mut b = c;
        for _ in 0..(m - i - 1) {
            b = mul(b, b, p, reciprocal);
        }
        r = mul(r, b, p, reciprocal);
        c = mul(b, b, p, reciprocal);
        t = mul(t, c, p, reciprocal);
        m = i;
    }
    r
}
