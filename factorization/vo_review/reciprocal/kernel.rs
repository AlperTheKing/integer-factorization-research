#[repr(C)]
#[derive(Default, Copy, Clone)]
pub struct Inv {
    inverse: u128,
    limit: u128,
}

impl Inv {
    pub fn from_low(p: u32, low: u64) -> Self {
        let x = u128::from(low);
        let divisor = u128::from(p);
        Self {
            inverse: x.wrapping_mul(2u128.wrapping_sub(x.wrapping_mul(divisor))),
            limit: u128::MAX / divisor,
        }
    }
    #[inline(always)]
    fn strip_word(&self, mut n: u64) -> (u64, u32) {
        let inverse = self.inverse as u64;
        let limit = (self.limit >> 64) as u64;
        let mut e = 0;
        loop {
            let y = n.wrapping_mul(inverse);
            if y > limit {
                return (n, e);
            }
            n = y;
            e += 1;
        }
    }
    #[inline(always)]
    pub fn strip(&self, mut n: u128, p: u32, known: bool) -> (u128, u32) {
        if n <= 1 {
            return (n, 0);
        }
        let mut e = 0;
        let mut certain = known;
        loop {
            let hi = (n >> 64) as u64;
            if hi == 0 {
                let (r, k) = self.strip_word(n as u64);
                return (u128::from(r), e + k);
            }
            if hi < u64::from(p) {
                let quotient = (n as u64).wrapping_mul(self.inverse as u64);
                if !certain && (u128::from(quotient) * u128::from(p) >> 64) as u64 != hi {
                    return (n, e);
                }
                let (r, k) = self.strip_word(quotient);
                return (u128::from(r), e + 1 + k);
            }
            let y = n.wrapping_mul(self.inverse);
            if !certain && y > self.limit {
                return (n, e);
            }
            n = y;
            e += 1;
            certain = false;
        }
    }
}

#[repr(C)]
pub struct Original {
    inv: u64,
    maxq: u64,
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn vo_rs_recip_setup(
    primes: *const u32,
    old: *const Original,
    inv: *mut Inv,
    n: i32,
) {
    for i in 2..n as usize {
        unsafe {
            inv.add(i)
                .write(Inv::from_low(*primes.add(i), (*old.add(i)).inv));
        }
    }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn vo_rs_strip(q: *mut u128, p: u32, inv: *const Inv) -> u32 {
    unsafe {
        let (r, e) = (*inv).strip(*q, p, false);
        *q = r;
        e
    }
}

#[inline(always)]
unsafe fn add_exp(fac: *mut u32, nfac: &mut usize, cap: usize, idx: usize, e: u32) {
    if e > 0 && *nfac < cap {
        unsafe { fac.add(*nfac).write(((idx as u32) << 8) | e) };
        *nfac += 1;
    }
}

#[repr(C)]
pub struct Chunk {
    product: u32,
    p64: u32,
    lo: u16,
    hi: u16,
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn vo_rs_chunked(
    q: *mut u128,
    primes: *const u32,
    inv: *const Inv,
    chunks: *const Chunk,
    n: i32,
    factors: *mut u32,
    initial: i32,
) -> i32 {
    let mut value = unsafe { *q };
    let mut nf = initial as usize;
    for ch in 0..n as usize {
        if value <= 1 {
            break;
        }
        let chunk = unsafe { &*chunks.add(ch) };
        let d = u64::from(chunk.product);
        let lo = value as u64;
        let hi = (value >> 64) as u64;
        let mut residue = if hi == 0 {
            lo % d
        } else {
            (lo % d + (hi % d) * u64::from(chunk.p64)) % d
        };
        for idx in usize::from(chunk.lo)..usize::from(chunk.hi) {
            let prime = unsafe { *primes.add(idx) };
            let data = unsafe { &*inv.add(idx) };
            let quo = residue.wrapping_mul(data.inverse as u64);
            if quo <= (data.limit >> 64) as u64 {
                let (reduced, e) = data.strip(value, prime, true);
                value = reduced;
                residue = quo;
                unsafe {
                    add_exp(factors, &mut nf, 30, idx, e);
                }
            }
        }
    }
    unsafe {
        *q = value;
    }
    nf as i32
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn vo_rs_direct(
    q: *mut u128,
    primes: *const u32,
    inv: *const Inv,
    end: i32,
    factors: *mut u32,
    initial: i32,
) -> i32 {
    let mut value = unsafe { *q };
    let mut nf = initial as usize;
    for idx in 2..end as usize {
        if value <= 1 {
            break;
        }
        let prime = unsafe { *primes.add(idx) };
        let (r, e) = unsafe { (*inv.add(idx)).strip(value, prime, false) };
        value = r;
        unsafe {
            add_exp(factors, &mut nf, 30, idx, e);
        }
    }
    unsafe {
        *q = value;
    }
    nf as i32
}

// Hits are a linked list; repeated indices and the existing append cap are preserved.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn vo_rs_stage3(
    q: *mut u128,
    primes: *const u32,
    inv: *const Inv,
    lg: *const u8,
    head: i16,
    indices: *const u16,
    links: *const i16,
    extra: *const i32,
    extras: i32,
    start: i32,
    factors: *mut u32,
    count: *mut i32,
    score: *mut i32,
) {
    let mut value = unsafe { *q };
    let mut nf = unsafe { *count } as usize;
    let mut s = unsafe { *score };
    let mut h = head;
    while h >= 0 {
        let at = h as usize;
        let idx = usize::from(unsafe { *indices.add(at) });
        let (r, e) = unsafe { (*inv.add(idx)).strip(value, *primes.add(idx), false) };
        if e > 0 {
            value = r;
            s -= i32::from(unsafe { *lg.add(idx) });
            unsafe {
                add_exp(factors, &mut nf, 150, idx, e);
            }
        }
        h = unsafe { *links.add(at) };
    }
    for k in 0..extras as usize {
        if value <= 1 {
            break;
        }
        let id = unsafe { *extra.add(k) };
        if id < start {
            continue;
        }
        let idx = id as usize;
        let (r, e) = unsafe { (*inv.add(idx)).strip(value, *primes.add(idx), false) };
        value = r;
        unsafe {
            add_exp(factors, &mut nf, 150, idx, e);
        }
    }
    unsafe {
        *q = value;
        *count = nf as i32;
        *score = s;
    }
}

#[cfg(test)]
mod tests;
