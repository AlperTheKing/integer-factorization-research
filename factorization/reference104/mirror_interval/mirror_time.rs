//! Scalar timing of producing the same list of within-half prime pairs.
use super::{sqrt_mod, Half, Pairs};
use std::collections::BTreeMap;
use std::hint::black_box;
use std::time::Instant;

#[derive(Clone, Copy)]
struct Policy {
    name: &'static str,
    gap: bool,
    sum: bool,
}
const POLICIES: [Policy; 4] = [
    Policy {
        name: "direct",
        gap: false,
        sum: false,
    },
    Policy {
        name: "gap",
        gap: true,
        sum: false,
    },
    Policy {
        name: "sum",
        gap: false,
        sum: true,
    },
    Policy {
        name: "gap_sum",
        gap: true,
        sum: true,
    },
];

#[derive(Clone, Copy)]
struct Entry {
    p: u32,
    inverse: u32,
    shift: u32,
}

fn digest(state: u64, frame: usize, p: u64, i: u64, j: u64) -> u64 {
    [frame as u64, p, i.min(j), i.max(j)]
        .into_iter()
        .fold(state, |s, t| (s ^ t).wrapping_mul(1099511628211))
}

fn solve(halves: &[Half], primes: &[u64], policy: Policy) -> (usize, u64, usize) {
    let h = halves[0];
    let det = h.b * h.b - h.a * h.c;
    let mut splitting = Vec::new();
    for &p in primes {
        if p <= h.width || p <= 2 {
            continue;
        }
        if let Some(root) = sqrt_mod(det.rem_euclid(p as i128) as u64, p) {
            // p>width and the two modular roots must be distinct to make a local pair.
            if root != 0 {
                splitting.push((p as u32, root as u32));
            }
        }
    }
    let mut lists = BTreeMap::new();
    let mut count = 0;
    let mut hash = 0;
    for (frame, half) in halves.iter().enumerate() {
        let m = half.a * half.d;
        let entries = lists.entry(m).or_insert_with(|| {
            let mut entries = Vec::new();
            for &(prime, root) in &splitting {
                let p = u64::from(prime);
                let inv = super::pow_mod(m.rem_euclid(p as i128) as u64, p - 2, p);
                let shift = u64::from(root) * inv % p;
                if policy.gap && p >= 2 * half.width - 1 {
                    let h = 2 * shift % p;
                    if h.min(p - h) >= half.width {
                        continue;
                    }
                }
                entries.push(Entry {
                    p: prime,
                    inverse: inv as u32,
                    shift: shift as u32,
                });
            }
            entries
        });
        for &Entry { p, inverse, shift } in entries.iter() {
            let p = u64::from(p);
            let shift = u64::from(shift);
            let b = half.b.rem_euclid(i128::from(p)) as u64 * u64::from(inverse) % p;
            if policy.sum && p > 2 * half.width - 3 {
                let twice = if b + b >= p { b + b - p } else { b + b };
                let sum = if half.positive {
                    if twice == 0 {
                        p
                    } else {
                        p - twice
                    }
                } else if twice > 2 {
                    twice - 2
                } else {
                    twice + p - 2
                };
                if sum > 2 * half.width - 3 {
                    continue;
                }
            }
            let x = if shift >= b { shift - b } else { p + shift - b };
            let x = half.coordinate(x, p);
            if x >= half.width {
                continue;
            }
            let other = p - shift;
            let y = if other >= b { other - b } else { p + other - b };
            let y = half.coordinate(y, p);
            if y < half.width {
                count += 1;
                hash = digest(hash, frame, p, x, y);
            }
        }
    }
    let space = splitting.capacity() * std::mem::size_of::<(u32, u32)>()
        + lists
            .values()
            .map(|v| v.capacity() * std::mem::size_of::<Entry>())
            .sum::<usize>();
    (count, hash, space)
}

pub(super) fn run(
    groups: &BTreeMap<u128, Vec<Half>>,
    primes: &[u64],
    expected: &BTreeMap<u128, Pairs>,
) {
    let control: BTreeMap<_, _> = expected
        .iter()
        .map(|(&n, pairs)| {
            let hash = pairs
                .matches
                .iter()
                .fold(0, |s, &(f, p, i, j)| digest(s, f, p, i, j));
            (n, (pairs.matches.len(), hash))
        })
        .collect();
    println!("round\tn_hex\tbits\tmethod\tns\tpairs\thash_hex\tvector_capacity_bytes");
    // The warmup is excluded. All four arms run one at a time and release their work arrays.
    for round in 0..=8 {
        for (input, (&n, halves)) in groups.iter().enumerate() {
            for j in 0..POLICIES.len() {
                let policy = POLICIES[(j + round + input) % POLICIES.len()];
                let start = Instant::now();
                let (k, hash, space) =
                    black_box(solve(black_box(halves), black_box(primes), policy));
                let elapsed = start.elapsed().as_nanos();
                assert_eq!((k, hash), control[&n]);
                if round > 0 {
                    println!(
                        "{round}\t{n:x}\t{}\t{}\t{elapsed}\t{k}\t{hash:x}\t{space}",
                        n.ilog2() + 1,
                        policy.name
                    );
                }
            }
        }
    }
}
