//! Count large primes occurring twice in one physical half-interval of an SIQS polynomial.
//! Read the published square_tail-halves.tsv on stdin. Compile without dependencies.
#[path = "mirror_time.rs"]
mod timing;

use std::collections::BTreeMap;
use std::env;
use std::io::{self, Read};

#[derive(Clone, Copy)]
struct Half {
    a: i128,
    b: i128,
    c: i128,
    d: i128,
    positive: bool,
    width: u64,
}

impl Half {
    fn value(&self, i: u64) -> i128 {
        let x = if self.positive {
            i as i128
        } else {
            -1 - i as i128
        };
        let z = self.d * x;
        (self.a * z + 2 * self.b) * z + self.c
    }

    fn coordinate(&self, root: u64, p: u64) -> u64 {
        if self.positive {
            root
        } else {
            p - 1 - root
        }
    }
}

fn primes(cap: usize) -> Vec<u64> {
    let mut composite = vec![false; cap + 1];
    for p in 2..=cap.isqrt() {
        if !composite[p] {
            for m in (p * p..=cap).step_by(p) {
                composite[m] = true;
            }
        }
    }
    (2..=cap)
        .filter(|&p| !composite[p])
        .map(|p| p as u64)
        .collect()
}

fn pow_mod(mut a: u64, mut k: u64, p: u64) -> u64 {
    let mut t = 1;
    while k != 0 {
        if k & 1 != 0 {
            t = t * a % p;
        }
        a = a * a % p;
        k >>= 1;
    }
    t
}

// Tonelli–Shanks, following the project's rust104/src/reference.rs.
fn sqrt_mod(a: u64, p: u64) -> Option<u64> {
    if a == 0 {
        return Some(0);
    }
    if pow_mod(a, (p - 1) / 2, p) != 1 {
        return None;
    }
    if p % 4 == 3 {
        return Some(pow_mod(a, (p + 1) / 4, p));
    }
    let mut m = (p - 1).trailing_zeros();
    let d = (p - 1) >> m;
    let mut z = 2;
    while pow_mod(z, (p - 1) / 2, p) == 1 {
        z += 1;
    }
    let mut c = pow_mod(z, d, p);
    let mut x = pow_mod(a, d.div_ceil(2), p);
    let mut t = pow_mod(a, d, p);
    while t != 1 {
        let mut i = 1;
        let mut test = t * t % p;
        while test != 1 {
            test = test * test % p;
            i += 1;
        }
        let b = pow_mod(c, 1 << (m - i - 1), p);
        x = x * b % p;
        c = b * b % p;
        t = t * c % p;
        m = i;
    }
    Some(x)
}

fn possible_sum(half: &Half, p: u64, b: u64, inv: u64) -> bool {
    if half.width < 2 {
        return false;
    }
    // In physical coordinates i,j in [0,W-1], their distinct sum is in [1,2W-3].
    // With negative x=-1-i the signed root sum changes to -2-i-j.
    let twice = 2 * b * inv % p;
    let residue = if half.positive {
        (p - twice) % p
    } else {
        (twice + p - 2) % p
    };
    let smallest = if residue == 0 { p } else { residue };
    smallest <= 2 * half.width - 3
}

fn projected(half: &Half, p: u64, b: u64, inv: u64, root: u64) -> [u64; 2] {
    [root, (p - root) % p].map(|s| half.coordinate((s + p - b) * inv % p, p))
}

#[derive(Default)]
struct Counts {
    candidates: usize,
    square_roots: usize,
    inverses: usize,
    first_square_roots: usize,
    projections: usize,
}
#[derive(Default, Debug, PartialEq, Eq)]
struct Pairs {
    // Keep individual coordinates so the two schedules must agree at every position.
    matches: Vec<(usize, u64, u64, u64)>,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Schedule {
    Direct,
    Sum,
    Gap,
}

fn study(frames: &[Half], primes: &[u64], schedule: Schedule) -> (Counts, Pairs, Vec<u32>) {
    let mut stats = Counts::default();
    let mut pairs = Pairs::default();
    let mut hits = vec![0; primes.len()];
    let mut roots = vec![None; primes.len()];
    let mut inverses = BTreeMap::new();
    let mut gaps = BTreeMap::new();
    let discriminant = frames[0].b * frames[0].b - frames[0].a * frames[0].c;
    for (frame, half) in frames.iter().enumerate() {
        assert_eq!(half.b * half.b - half.a * half.c, discriminant);
        let inverse_row = inverses
            .entry(half.a * half.d)
            .or_insert_with(|| vec![0; primes.len()]);
        let mut gap_row = (schedule == Schedule::Gap).then(|| {
            gaps.entry(half.a * half.d)
                .or_insert_with(|| vec![u64::MAX; primes.len()])
        });
        for (index, &p) in primes.iter().enumerate() {
            if p <= half.width || p <= 2 {
                continue;
            }
            stats.candidates += 1;
            let b = half.b.rem_euclid(p as i128) as u64;
            let root_at = |stats: &mut Counts, slot: &mut Option<Option<u64>>| {
                if slot.is_none() {
                    stats.square_roots += 1;
                    let d = discriminant.rem_euclid(p as i128) as u64;
                    *slot = Some(sqrt_mod(d, p));
                }
                slot.unwrap()
            };
            // The ordinary schedule can reject nonsplitting primes before computing an inverse.
            if schedule != Schedule::Sum && root_at(&mut stats, &mut roots[index]).is_none() {
                continue;
            }
            if schedule == Schedule::Sum && roots[index] == Some(None) {
                continue;
            }
            let inv_slot = &mut inverse_row[index];
            if *inv_slot == 0 {
                let den = (half.a * half.d).rem_euclid(p as i128) as u64;
                // Contract on these frames: A and d have no prime divisors >W.
                assert_ne!(den, 0);
                *inv_slot = pow_mod(den, p - 2, p);
                stats.inverses += 1;
            }
            let inv = *inv_slot;
            if schedule == Schedule::Sum && !possible_sum(half, p, b, inv) {
                continue;
            }
            let Some(r) = root_at(&mut stats, &mut roots[index]) else {
                continue;
            };
            if let Some(row) = gap_row.as_deref_mut() {
                if row[index] == u64::MAX {
                    let h = 2 * r * inv % p;
                    row[index] = h.min(p - h);
                }
                if row[index] == 0 || row[index] >= half.width {
                    continue;
                }
            }
            stats.projections += 1;
            let [x, y] = projected(half, p, b, inv, r);
            if x < half.width {
                assert_eq!(half.value(x).rem_euclid(p as i128), 0);
                hits[index] += 1;
            }
            if x != y && y < half.width {
                assert_eq!(half.value(y).rem_euclid(p as i128), 0);
                hits[index] += 1;
                if x < half.width {
                    pairs.matches.push((frame, p, x.min(y), x.max(y)));
                }
            }
        }
        if frame == 0 {
            stats.first_square_roots = stats.square_roots;
        }
    }
    (stats, pairs, hits)
}

fn main() {
    let cap: usize = env::args()
        .nth(1)
        .unwrap_or_else(|| "131071".into())
        .parse()
        .unwrap();
    assert!((3..=1_000_000).contains(&cap));
    let primes = primes(cap);
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut groups = BTreeMap::<u128, Vec<Half>>::new();
    for line in input.lines().skip(1) {
        let f: Vec<&str> = line.split('\t').collect();
        let n = u128::from_str_radix(f[0], 16).unwrap();
        let frames = groups.entry(n).or_default();
        assert_eq!(frames.len() + 1, f[1].parse::<usize>().unwrap());
        frames.push(Half {
            positive: f[2] == "1",
            width: f[3].parse().unwrap(),
            d: 1 + f[5].parse::<i128>().unwrap(),
            a: i128::from_str_radix(f[6], 16).unwrap(),
            b: i128::from_str_radix(f[7], 16).unwrap(),
            c: i128::from_str_radix(f[8], 16).unwrap(),
        });
    }
    if env::args().nth(2).as_deref() == Some("--time") {
        let mut exact = BTreeMap::new();
        for (&n, frames) in &groups {
            assert!(frames.iter().all(|h| h.width == frames[0].width));
            let (_, pairs, _) = study(frames, &primes, Schedule::Direct);
            exact.insert(n, pairs);
        }
        timing::run(&groups, &primes, &exact);
        return;
    }
    println!("n_hex\tbits\thalves\twidth\tcap\tprime_halves\troot_direct_first\troot_mirror_first\troot_direct\troot_mirror\tinv_direct\tinv_mirror\tproject_direct\tproject_mirror\tproject_gap\tpaired_in_half\tall_repeat_incidences\tall_hit_incidences");
    for (n, frames) in groups {
        assert!(frames.iter().all(|h| h.width == frames[0].width));
        let (base, pairs, hits) = study(&frames, &primes, Schedule::Direct);
        let (filtered, mirror_pairs, _) = study(&frames, &primes, Schedule::Sum);
        let (gap, gap_pairs, _) = study(&frames, &primes, Schedule::Gap);
        assert_eq!(pairs, mirror_pairs);
        assert_eq!(pairs, gap_pairs);
        assert_eq!(base.square_roots, gap.square_roots);
        assert_eq!(base.inverses, gap.inverses);
        assert_eq!(base.candidates, filtered.candidates);
        let repeat: u32 = hits.iter().filter(|&&v| v > 1).sum();
        println!(
            "{n:x}\t{}\t{}\t{}\t{cap}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{repeat}\t{}",
            n.ilog2() + 1,
            frames.len(),
            frames[0].width,
            base.candidates,
            base.first_square_roots,
            filtered.first_square_roots,
            base.square_roots,
            filtered.square_roots,
            base.inverses,
            filtered.inverses,
            base.projections,
            filtered.projections,
            gap.projections,
            pairs.matches.len(),
            hits.iter().sum::<u32>()
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_with_unsigned_and_negative_positions() {
        let primes = primes(2003);
        for width in [2, 5, 16, 39] {
            for positive in [true, false] {
                for d in [1, 2] {
                    for (a, b, c) in [
                        (1, 3, -10),
                        (1, -17, 2),
                        (2, 0, -2),
                        (2, 7, -7),
                        (1, -5, 25),
                    ] {
                        let half = Half {
                            a,
                            b,
                            c,
                            d,
                            positive,
                            width,
                        };
                        let mut expected = Pairs::default();
                        for &p in primes.iter().filter(|&&p| p > width && p > 2) {
                            let hits: Vec<_> = (0..width)
                                .filter(|&i| half.value(i) % p as i128 == 0)
                                .collect();
                            if let [x, y] = hits[..] {
                                expected.matches.push((0, p, x, y));
                            }
                            assert!(hits.len() <= 2);
                        }
                        for schedule in [Schedule::Direct, Schedule::Sum, Schedule::Gap] {
                            let (_, pairs, _) = study(&[half], &primes, schedule);
                            assert_eq!(pairs, expected);
                        }
                    }
                }
            }
        }
    }
}
