#[path = "fill.rs"]
mod fill;

extern "C" {
    fn tifa_stock_fill_range(
        data: *mut u8,
        width: u32,
        primes: *const u32,
        logs: *const u8,
        roots1: *mut i32,
        roots2: *mut i32,
        from: u32,
        to: u32,
    );
}

fn check(
    width: usize,
    primes: &[u32],
    logs: &[u8],
    roots1: &[i32],
    roots2: &[i32],
    first: usize,
    avoid: &[u32],
    seed: u8,
) {
    const SLACK: usize = 64;
    let init: Vec<u8> = (0..width + SLACK + 3)
        .map(|i| (i as u8).wrapping_mul(37).wrapping_add(seed))
        .collect();
    let mut stock = init.clone();
    let mut new = init.clone();
    let mut simple = init.clone();
    let mut counts = vec![0; primes.len()];
    let mut r1 = roots1.to_vec();
    let mut r2 = roots2.to_vec();
    unsafe {
        fill::tifa_fill_counts(
            counts.as_mut_ptr(),
            primes.as_ptr(),
            primes.len() as u32,
            width as u32,
        );
        let mut start = None;
        // Group contiguous active primes independently of the C/Rust cursor logic.
        for j in 0..=primes.len() {
            if j < primes.len() && j >= first && !avoid.contains(&(j as u32)) {
                start.get_or_insert(j);
                for offset in [roots1[j], roots2[j]] {
                    for i in (offset as usize..width).step_by(primes[j] as usize) {
                        simple[i] = simple[i].wrapping_sub(logs[j]);
                    }
                }
            } else if let Some(lo) = start.take() {
                tifa_stock_fill_range(
                    stock.as_mut_ptr(),
                    width as u32,
                    primes.as_ptr(),
                    logs.as_ptr(),
                    r1.as_mut_ptr(),
                    r2.as_mut_ptr(),
                    lo as u32,
                    j as u32,
                );
            }
        }
        fill::tifa_rust_fill_single(
            new.as_mut_ptr(),
            width as u32,
            primes.as_ptr(),
            logs.as_ptr(),
            roots1.as_ptr(),
            roots2.as_ptr(),
            counts.as_ptr(),
            primes.len() as u32,
            first as u32,
            avoid.as_ptr(),
            avoid.len() as u32,
        );
    }
    assert_eq!(&new[..width], &simple[..width]);
    assert_eq!(&new[..width], &stock[..width]);
    assert_eq!(&new[width + 1..], &init[width + 1..]);
    assert_eq!(&stock[width + SLACK..], &init[width + SLACK..]);
}

#[test]
fn every_root_pair_and_tail_at_small_widths() {
    for p in [2, 3, 5, 7, 11, 13, 17, 19, 23] {
        for width in 1..=37 {
            for x in 0..p {
                for y in 0..p {
                    check(width, &[p], &[203], &[x as i32], &[y as i32], 0, &[], 199);
                }
            }
        }
    }
}

#[test]
fn random_full_widths_including_duplicate_roots_and_skips() {
    let mut rng = 0x1961d1d4cc216390u64;
    let mut next = || {
        rng ^= rng << 13;
        rng ^= rng >> 7;
        rng ^= rng << 17;
        rng
    };
    let mut primes = Vec::new();
    for n in 2u32.. {
        if !(2..).take_while(|d| d * d <= n).any(|d| n % d == 0) {
            primes.push(n);
            if primes.len() == 256 {
                break;
            }
        }
    }
    for _ in 0..250 {
        let n = (next() % 256 + 1) as usize;
        let p = &primes[..n];
        let width = 1 + (next() % 19000) as usize;
        let first = next() as usize % (n + 1);
        let logs: Vec<_> = (0..n).map(|_| next() as u8).collect();
        let x: Vec<_> = p.iter().map(|&q| (next() % q as u64) as i32).collect();
        let y: Vec<_> = p
            .iter()
            .enumerate()
            .map(|(i, &q)| {
                if i % 7 == 0 {
                    x[i]
                } else {
                    (next() % q as u64) as i32
                }
            })
            .collect();
        let skip: Vec<_> = (0..n)
            .filter(|_| next() % 19 == 0)
            .map(|i| i as u32)
            .collect();
        check(width, p, &logs, &x, &y, first, &skip, next() as u8);
    }
    let x: Vec<_> = primes.iter().map(|&p| p as i32 - 1).collect();
    check(
        65536,
        &primes,
        &[255; 256],
        &x,
        &x,
        0,
        &[0, 4, 128, 255],
        255,
    );
}
