//! Single-chunk SIQS score marking. Geometry depends only on the sorted
//! factor base and chunk width and is shared across polynomials in one context.
const SHORT: u32 = 1 << 31;
const MAX_FIXED: u32 = 15;

#[no_mangle]
pub unsafe extern "C" fn tifa_fill_counts(
    table: *mut u32,
    primes: *const u32,
    count: u32,
    width: u32,
) {
    // On this ABI the caller supplies at most 1,024 strictly increasing primes.
    let mut end = count as usize;
    let mut previous = u32::MAX;
    for i in (0..count as usize).rev() {
        let hits = width / std::num::NonZeroU32::new_unchecked(*primes.add(i));
        if hits != previous {
            end = i + 1;
            previous = hits;
        }
        *table.add(i) = if hits <= MAX_FIXED {
            SHORT | ((end as u32) << 8) | hits
        } else {
            hits
        };
    }
}

#[inline(always)]
unsafe fn mark(bytes: *mut u8, i: usize, logp: u8) {
    let v = bytes.add(i);
    *v = (*v).wrapping_sub(logp);
}

#[derive(Copy, Clone)]
struct Half {
    bytes: *mut u8,
    width: usize,
    primes: *const u32,
    logs: *const u8,
    first_root: *const i32,
    second_root: *const i32,
}

impl Half {
    #[inline(always)]
    unsafe fn paint<const NEG: bool, const FIXED: usize>(self, i: usize, count: usize) {
        let step = *self.primes.add(i) as usize;
        let weight = *self.logs.add(i);
        let mut x = *self.first_root.add(i) as usize;
        let mut y = *self.second_root.add(i) as usize;
        if NEG {
            x = step - 1 - x;
            y = step - 1 - y;
        }
        if FIXED <= MAX_FIXED as usize {
            for _ in 0..FIXED {
                mark(self.bytes, x, weight);
                mark(self.bytes, y, weight);
                x += step;
                y += step;
            }
        } else {
            let mut left = count;
            while left >= 4 {
                for d in 0..4 {
                    mark(self.bytes, x + d * step, weight);
                    mark(self.bytes, y + d * step, weight);
                }
                x += 4 * step;
                y += 4 * step;
                left -= 4;
            }
            for _ in 0..left {
                mark(self.bytes, x, weight);
                mark(self.bytes, y, weight);
                x += step;
                y += step;
            }
        }
        mark(self.bytes, x.min(self.width), weight);
        mark(self.bytes, y.min(self.width), weight);
    }

    #[inline(always)]
    unsafe fn group<const NEG: bool, const HITS: usize>(self, start: usize, end: usize) {
        for i in start..end {
            self.paint::<NEG, HITS>(i, HITS);
        }
    }

    unsafe fn span<const NEG: bool>(self, mut i: usize, end: usize, table: *const u32) {
        while i < end {
            let entry = *table.add(i);
            if entry & SHORT != 0 {
                break;
            }
            self.paint::<NEG, 16>(i, entry as usize);
            i += 1;
        }
        while i < end {
            let entry = *table.add(i);
            let next = end.min(((entry & !SHORT) >> 8) as usize);
            macro_rules! dispatch {
                ($($hits:literal),*) => {
                    match entry & MAX_FIXED {
                        $($hits => self.group::<NEG, $hits>(i, next),)*
                        _ => self.group::<NEG, 15>(i, next),
                    }
                };
            }
            dispatch!(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14);
            i = next;
        }
    }
}

// Matches the two existing entry points and the caller's one-byte writable
// slack. Each omission index removes exactly one prime from a half.
macro_rules! entry {
    ($name:ident, $negative:literal) => {
        #[no_mangle]
        pub unsafe extern "C" fn $name(
            bytes: *mut u8,
            width: u32,
            primes: *const u32,
            logs: *const u8,
            first_root: *const i32,
            second_root: *const i32,
            table: *const u32,
            count: u32,
            first: u32,
            avoid: *const u32,
            navoid: u32,
        ) {
            let half = Half {
                bytes,
                width: width as usize,
                primes,
                logs,
                first_root,
                second_root,
            };
            let mut from = first;
            for k in 0..navoid {
                let to = count.min(*avoid.add(k as usize));
                half.span::<$negative>(from as usize, to as usize, table);
                from = from.max(to + 1);
            }
            half.span::<$negative>(from as usize, count as usize, table);
        }
    };
}
entry!(tifa_rust_fill_single, false);
entry!(tifa_rust_fill_negative, true);

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn painted_coordinates_and_guard_agree() {
        let primes: Vec<u32> = (2..=997).filter(|&p| (2..p).all(|i| p % i != 0)).collect();
        let lengths = [1, 2, 15, 16, 17, 73, 257, 8192, 16383];
        for width in lengths {
            let mut table = vec![0; primes.len()];
            unsafe {
                tifa_fill_counts(
                    table.as_mut_ptr(),
                    primes.as_ptr(),
                    primes.len() as u32,
                    width,
                )
            };
            let avoid = [1, 4, 6, 9, 31, 99];
            let first = 3;
            for seed in 0..5u32 {
                let roots = |k: u32| {
                    primes
                        .iter()
                        .map(|&p| ((k * seed * 11 + 73) % p) as i32)
                        .collect::<Vec<_>>()
                };
                let x = roots(7);
                let y = roots(13);
                let logs: Vec<u8> = primes.iter().map(|&p| p as u8).collect();
                for neg in [false, true] {
                    let mut actual = vec![47u8; width as usize + 2];
                    let mut expected = actual.clone();
                    for i in first..primes.len() {
                        if avoid.contains(&(i as u32)) {
                            continue;
                        }
                        for root in [x[i], y[i]] {
                            let start = if neg {
                                primes[i] - 1 - root as u32
                            } else {
                                root as u32
                            };
                            for j in (start..width).step_by(primes[i] as usize) {
                                expected[j as usize] = expected[j as usize].wrapping_sub(logs[i]);
                            }
                        }
                    }
                    let fill = if neg {
                        tifa_rust_fill_negative
                    } else {
                        tifa_rust_fill_single
                    };
                    unsafe {
                        fill(
                            actual.as_mut_ptr(),
                            width,
                            primes.as_ptr(),
                            logs.as_ptr(),
                            x.as_ptr(),
                            y.as_ptr(),
                            table.as_ptr(),
                            primes.len() as u32,
                            first as u32,
                            avoid.as_ptr(),
                            avoid.len() as u32,
                        )
                    };
                    assert_eq!(&actual[..width as usize], &expected[..width as usize]);
                    assert_eq!(actual[width as usize + 1], 47);
                }
            }
        }
    }
}
