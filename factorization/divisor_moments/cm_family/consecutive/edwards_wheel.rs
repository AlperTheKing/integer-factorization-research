// Read the pinned upstream header and test which comparison columns distinguish orders.
use std::collections::HashSet;
use std::{env, fs};

fn prime(n: usize) -> bool {
    n >= 2 && (2..=n.isqrt()).all(|d| n % d != 0)
}

fn minimum(pairs: &[(usize, usize)], admit: impl Fn(usize) -> bool) -> (usize, usize) {
    let words = pairs.len().div_ceil(64);
    let mut profiles = HashSet::from([vec![0u64; words]]);
    let max_order = pairs.iter().map(|&(_, sum)| sum).max().unwrap();
    for h in (1..=max_order).filter(|&h| admit(h)) {
        let mut profile = vec![0u64; words];
        for (col, &(diff, sum)) in pairs.iter().enumerate() {
            if diff % h == 0 || sum % h == 0 {
                profile[col / 64] |= 1u64 << (col % 64);
            }
        }
        profiles.insert(profile);
    }
    let mut forced = vec![0u64; words];
    for profile in &profiles {
        let mut neighbor = profile.clone();
        for col in 0..pairs.len() {
            let mask = 1u64 << (col % 64);
            let word = col / 64;
            if forced[word] & mask == 0 {
                neighbor[word] ^= mask;
                if profiles.contains(&neighbor) {
                    forced[word] |= mask;
                }
                neighbor[word] ^= mask;
            }
        }
    }
    let projected: HashSet<Vec<_>> = profiles
        .iter()
        .map(|p| {
            p.iter()
                .zip(&forced)
                .map(|(bits, keep)| bits & keep)
                .collect()
        })
        .collect();
    // The lower bound is attained if the necessary columns already distinguish all profiles.
    assert_eq!(profiles.len(), projected.len());
    let count = forced.iter().map(|w| w.count_ones() as usize).sum();
    (count, profiles.len())
}

fn main() {
    let header = fs::read_to_string(env::args().nth(1).expect("path to edw_tiny_v2.h")).unwrap();
    println!("B1\tcolumns\tprime_min\tprime_profiles\tall_min\tall_profiles");
    let mut levels = 0;
    for declaration in header.split("static const uint8_t edw2_s2_").skip(1) {
        let (level, rest) = declaration.split_once('[').unwrap();
        let b1: usize = level.parse().unwrap();
        let (size, rest) = rest.split_once(']').unwrap();
        let (_, body) = rest.split_once('{').unwrap();
        let (body, _) = body.split_once('}').unwrap();
        let bytes: Vec<usize> = body
            .split(',')
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(|s| s.parse().unwrap())
            .collect();
        assert_eq!(bytes.len(), size.parse::<usize>().unwrap());
        let mut a: usize = 30;
        let mut pairs = Vec::new();
        for b in bytes {
            if b == 0 {
                a += 120;
            } else {
                assert!(b < 60 && a != b);
                pairs.push((a.abs_diff(b), a + b));
            }
        }
        let (pmin, pc) = minimum(&pairs, |h| h > b1 && prime(h));
        let (amin, ac) = minimum(&pairs, |_| true);
        println!("{b1}\t{}\t{pmin}\t{pc}\t{amin}\t{ac}", pairs.len());
        levels += 1;
    }
    assert_eq!(levels, 8);
}
