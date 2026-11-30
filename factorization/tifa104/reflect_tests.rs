include!(env!("REFLECT_KERNEL_RS"));

#[test]
fn reflected_hits_match_signed_coordinates_with_poisoned_skipped_roots() {
    let primes = [2u32, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31];
    let logs = [1u8, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
    for width in [1usize, 3, 7, 32, 63, 128, 257] {
        let counts = primes.map(|p| width as u32 / p);
        for first in [0usize, 3, 7, primes.len()] {
            for avoided in [vec![], vec![0, 4, 9], vec![3, 4, 5, 6]] {
                for seed in [0, 1, 17] {
                    let active = |i: usize| i >= first && !avoided.contains(&(i as u32));
                    let roots = |i: usize, a: i32| {
                        if active(i) {
                            (seed * (i as i32 + 1) + a).rem_euclid(primes[i] as i32)
                        } else {
                            i32::MIN
                        }
                    };
                    let r1: [_; 11] = std::array::from_fn(|i| roots(i, 0));
                    let r2: [_; 11] = std::array::from_fn(|i| roots(i, -seed));
                    let mut actual = vec![1u8; width + 64];
                    let mut expected = vec![1u8; width];
                    for (j, score) in expected.iter_mut().enumerate() {
                        let x = -1 - j as i32;
                        for (i, &p) in primes.iter().enumerate().filter(|(i, _)| active(*i)) {
                            for r in [r1[i], r2[i]] {
                                if x.rem_euclid(p as i32) == r {
                                    *score = score.wrapping_sub(logs[i]);
                                }
                            }
                        }
                    }
                    unsafe {
                        tifa_rust_fill_negative(actual.as_mut_ptr(), width as u32, primes.as_ptr(),
                            logs.as_ptr(), r1.as_ptr(), r2.as_ptr(), counts.as_ptr(), primes.len() as u32,
                            first as u32, avoided.as_ptr(), avoided.len() as u32);
                    }
                    assert_eq!(&actual[..width], expected);
                    assert!(actual[width + 1..].iter().all(|&v| v == 1));
                }
            }
        }
    }
}
