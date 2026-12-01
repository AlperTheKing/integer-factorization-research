use super::*;

fn low_inverse(p: u32) -> u64 {
    // Independently lift one inverse bit at a time, without the production Newton step.
    let mut x = 1u64;
    for i in 1..64 {
        if x.wrapping_mul(u64::from(p)) & (1u64 << i) != 0 {
            x |= 1u64 << i;
        }
    }
    assert_eq!(x.wrapping_mul(u64::from(p)), 1);
    x
}
fn naive(mut q: u128, p: u32) -> (u128, u32) {
    let mut e = 0;
    if q > 0 {
        while q % u128::from(p) == 0 {
            q /= u128::from(p);
            e += 1;
        }
    }
    (q, e)
}
fn validate(p: u32, k: u128, inv: Inv) {
    let want = naive(k, p);
    assert_eq!(inv.strip(k, p, false), want);
    if want.1 > 0 {
        assert_eq!(inv.strip(k, p, true), want);
    }
}
fn random(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e3779b97f4a7c15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}
#[test]
fn exact_and_valuations() {
    let mut checked = 0;
    let mut seed = 0x450a9fc6350e7b2d;
    let numbers = (3u32..1024)
        .step_by(2)
        .chain([65521, 65537, 104729, 2147483647, 4294967291]);
    for p in numbers {
        let inv = Inv::from_low(p, low_inverse(p));
        assert_eq!(u128::from(p).wrapping_mul(inv.inverse), 1);
        for q in [
            0,
            1,
            u128::MAX,
            u128::MAX - 1,
            u128::from(u64::MAX),
            1u128 << 64,
            (1u128 << 64) + 1,
        ] {
            validate(p, q, inv);
            checked += 1;
        }
        let mut power = 1u128;
        while let Some(next) = power.checked_mul(u128::from(p)) {
            for n in [next - 1, next, next + 1] {
                validate(p, n, inv);
                checked += 1;
            }
            power = next;
        }
        for _ in 0..128 {
            let r = random(&mut seed);
            for hi in [
                0,
                u64::from(p) - 1,
                u64::from(p),
                u64::from(p) + 1,
                random(&mut seed),
            ] {
                let q = (u128::from(hi) << 64) | u128::from(r);
                for n in [q, q / u128::from(p) * u128::from(p)] {
                    validate(p, n, inv);
                    checked += 1;
                }
            }
            let q = inv.limit;
            for n in [q - 1, q, q + 1] {
                validate(p, n.wrapping_mul(u128::from(p)), inv);
                checked += 1;
            }
        }
    }
    println!("{checked} independently divided boundary, power and randomized cases");
}

#[test]
fn batch_valuations() {
    let primes = [0, 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47];
    let mut desc = [Inv::default(); 16];
    for i in 2..primes.len() {
        desc[i] = Inv::from_low(primes[i], low_inverse(primes[i]));
    }
    let ch = |lo: usize, hi: usize| {
        let prod = primes[lo..hi].iter().product::<u32>();
        Chunk {
            product: prod,
            p64: ((1u128 << 64) % u128::from(prod)) as u32,
            lo: lo as u16,
            hi: hi as u16,
        }
    };
    let chunks = [ch(2, 8), ch(8, 12), ch(12, 16)];
    let mut seed = 0x20791366ac06ad8d;
    for i in 0..10_000 {
        let mut q = (u128::from(random(&mut seed)) << 64) | u128::from(random(&mut seed));
        if i % 3 == 0 {
            q >>= 64;
        }
        if i % 5 == 0 {
            q = (u128::from(random(&mut seed)) | 1) * (3u128.pow(8) * 7 * 17 * 37);
        }
        if q == 0 {
            q = 1;
        }
        let mut reference = q;
        let mut want = vec![256];
        for (i, &p) in primes.iter().enumerate().skip(2) {
            let (r, e) = naive(reference, p);
            reference = r;
            if e > 0 {
                want.push((i as u32) << 8 | e);
            }
        }
        for variant in 0..2 {
            let mut value = q;
            let mut out = [0u32; 32];
            out[0] = 256;
            let count = unsafe {
                if variant == 0 {
                    vo_rs_direct(
                        &mut value,
                        primes.as_ptr(),
                        desc.as_ptr(),
                        16,
                        out.as_mut_ptr(),
                        1,
                    )
                } else {
                    vo_rs_chunked(
                        &mut value,
                        primes.as_ptr(),
                        desc.as_ptr(),
                        chunks.as_ptr(),
                        3,
                        out.as_mut_ptr(),
                        1,
                    )
                }
            };
            assert_eq!(value, reference);
            assert_eq!(&out[..count as usize], want);
        }
        // Duplicate linked hit on prime 7, extra A-primes may overlap previous hits.
        let ids = [4u16, 5, 4, 7, 15];
        let links = [1i16, 2, 3, 4, -1];
        let extras = [2, 3, 4, 6, 12, 13];
        let weights = [1u8, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15];
        let mut r = q;
        let mut want_score = 42;
        let mut pairs = vec![];
        for idx in ids.map(usize::from) {
            let (next, e) = naive(r, primes[idx]);
            r = next;
            if e > 0 {
                pairs.push((idx as u32) << 8 | e);
                want_score -= i32::from(weights[idx]);
            }
        }
        for idx in extras.map(|j| j as usize).into_iter().filter(|&j| j >= 4) {
            let (next, e) = naive(r, primes[idx]);
            r = next;
            if e > 0 {
                pairs.push((idx as u32) << 8 | e);
            }
        }
        let mut out = [0u32; 160];
        let mut count = if i % 2 == 0 { 0 } else { 149 };
        let before = count as usize;
        let mut s = 42;
        let mut value = q;
        unsafe {
            vo_rs_stage3(
                &mut value,
                primes.as_ptr(),
                desc.as_ptr(),
                weights.as_ptr(),
                0,
                ids.as_ptr(),
                links.as_ptr(),
                extras.as_ptr(),
                extras.len() as i32,
                4,
                out.as_mut_ptr(),
                &mut count,
                &mut s,
            );
        }
        assert_eq!(s, want_score);
        assert_eq!(value, r);
        assert_eq!(
            &out[before..count as usize],
            &pairs[..pairs.len().min(150 - before)]
        );
    }
}
