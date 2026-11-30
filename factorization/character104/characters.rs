//! Audit the first negative Jacobi character on the fixed synthetic semiprime panel.
//! rustc --edition=2021 -O characters.rs -o /tmp/characters && /tmp/characters
//! Pass `--window` to audit all small bases with known-factor CRT exclusions.

use std::collections::BTreeMap;

const PANEL: &str = include_str!("../reference104/replication-inputs.tsv");

fn jacobi(mut a: u128, mut n: u128) -> i8 {
    assert!(n % 2 == 1);
    let mut sign = 1;
    a %= n;
    while a != 0 {
        let shift = a.trailing_zeros();
        a >>= shift;
        if shift % 2 == 1 && matches!(n % 8, 3 | 5) {
            sign = -sign;
        }
        if a % 4 == 3 && n % 4 == 3 {
            sign = -sign;
        }
        (a, n) = (n % a, a);
    }
    if n == 1 {
        sign
    } else {
        0
    }
}

fn add_mod(a: u128, b: u128, n: u128) -> u128 {
    if a >= n - b {
        a - (n - b)
    } else {
        a + b
    }
}

fn mul_mod(mut a: u128, mut b: u128, n: u128) -> u128 {
    if let Some(product) = a.checked_mul(b) {
        return product % n;
    }
    let mut product = 0;
    while b != 0 {
        if b & 1 == 1 {
            product = add_mod(product, a, n);
        }
        a = add_mod(a, a, n);
        b >>= 1;
    }
    product
}

fn power_mod(mut a: u128, mut e: u128, n: u128) -> u128 {
    let mut result = 1;
    a %= n;
    while e != 0 {
        if e & 1 == 1 {
            result = mul_mod(result, a, n);
        }
        a = mul_mod(a, a, n);
        e >>= 1;
    }
    result
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

// Uses only the published product. A negative character exists for the
// distinct odd prime pairs in this panel, since both local signs occur.
fn first_witness(n: u128) -> Option<(u128, u128, u128)> {
    let a = (2..n).find(|&a| jacobi(a, n) == -1)?;
    let (minus, plus) = euler_gcds(a, n);
    Some((a, minus, plus))
}

fn euler_gcds(a: u128, n: u128) -> (u128, u128) {
    let x = power_mod(a, (n - 1) / 2, n);
    (gcd(x.abs_diff(1), n), gcd(x + 1, n))
}

// Called after witness selection. Euler's criterion checks the signs via an
// independent algorithm, using the two certified prime labels.
fn local_sign(a: u128, p: u128) -> i8 {
    let x = power_mod(a, (p - 1) / 2, p);
    if x == 1 {
        1
    } else {
        assert_eq!(x, p - 1);
        -1
    }
}

fn first_witness_report() {
    let hex = |s: &str| u128::from_str_radix(s, 16).unwrap();
    let mut frequencies = BTreeMap::new();
    let (mut minus_plus, mut plus_minus, mut both_one, mut splits, mut rows) = (0, 0, 0, 0, 0);
    for line in PANEL.lines().skip(1) {
        let fields: [&str; 6] = line.split('\t').collect::<Vec<_>>().try_into().unwrap();
        let n = hex(fields[3]);
        let (a, minus, plus) = first_witness(n).expect("no negative Jacobi character");

        let (p, q) = (hex(fields[4]), hex(fields[5]));
        assert_eq!(p.checked_mul(q), Some(n));
        assert_ne!(p, q);
        match (local_sign(a, p), local_sign(a, q)) {
            (-1, 1) => minus_plus += 1,
            (1, -1) => plus_minus += 1,
            _ => panic!("witness disagrees with certified prime labels for {n}"),
        }
        for g in [minus, plus] {
            assert!(g == 1 || g == n || g == p || g == q);
        }
        splits += usize::from([minus, plus].iter().any(|g| (2..n).contains(g)));
        both_one += usize::from(minus == 1 && plus == 1);
        *frequencies.entry(a).or_insert(0) += 1;
        rows += 1;
    }
    println!("inputs {rows}\nleast_negative_jacobi frequencies {frequencies:?}");
    println!("local_signs (-,+) {minus_plus} (+,-) {plus_minus}");
    println!("proper_factor {splits}\nboth_gcds_one {both_one}");
}

// For p | N, the half power is ±1 in F_p exactly when a^(N−1) = 1.
// For units its order divides p−1, and gcd(N−1,p−1) = gcd(q−1,p−1) = g.
// Nonunits modulo p give zero for both positive powers.
fn local_euler_hit(a: u128, g: u128, p: u64) -> bool {
    power_mod(a, g, u128::from(p)) == 1
}

fn window_report() {
    let mut inputs = 0;
    let mut bases = 0;
    let mut negative = 0;
    let mut local_hits = 0;
    let mut negative_hits = 0;
    let mut splits = 0;
    let mut negative_splits = 0;
    let mut split_inputs = 0;
    let mut negative_split_inputs = 0;
    let (mut min_cap, mut max_cap) = (u32::MAX, 0);
    for line in PANEL.lines().skip(1) {
        let fields: [&str; 6] = line.split('\t').collect::<Vec<_>>().try_into().unwrap();
        let n = u128::from_str_radix(fields[3], 16).unwrap();
        let bits = n.ilog2() + 1;
        assert_eq!(bits, fields[2].parse::<u32>().unwrap());
        // ln N < bits·ln 2 < 7·bits/10. The ceil is calculated in integers.
        let cap = (7 * bits).pow(2).div_ceil(100);
        min_cap = min_cap.min(cap);
        max_cap = max_cap.max(cap);
        let p = u64::from_str_radix(fields[4], 16).unwrap();
        let q = u64::from_str_radix(fields[5], 16).unwrap();
        assert_eq!(u128::from(p) * u128::from(q), n);
        assert_ne!(p, q);
        let order_gcd = gcd(u128::from(p - 1), u128::from(q - 1));
        let mut split_this_input = false;
        let mut negative_split_this_input = false;
        for a in 2..=u128::from(cap) {
            bases += 1;
            let symbol = jacobi(a, n);
            negative += usize::from(symbol == -1);
            if !local_euler_hit(a, order_gcd, p) && !local_euler_hit(a, order_gcd, q) {
                continue;
            }
            local_hits += 1;
            negative_hits += usize::from(symbol == -1);
            let (minus, plus) = euler_gcds(a, n);
            assert!(minus > 1 || plus > 1);
            let split = (2..n).contains(&minus) || (2..n).contains(&plus);
            splits += usize::from(split);
            negative_splits += usize::from(split && symbol == -1);
            split_this_input |= split;
            negative_split_this_input |= split && symbol == -1;
            println!(
                "hit seed={} id={} n={n:x} a={a} jacobi={symbol} gcd_minus={minus} gcd_plus={plus}",
                fields[0], fields[1]
            );
        }
        split_inputs += usize::from(split_this_input);
        negative_split_inputs += usize::from(negative_split_this_input);
        inputs += 1;
    }
    println!("inputs {inputs} caps {min_cap}..={max_cap} bases {bases} negative_jacobi {negative}");
    println!("local_euler_hits {local_hits} negative_jacobi_hits {negative_hits}");
    println!("proper_factor_bases {splits} negative_jacobi_factor_bases {negative_splits}");
    println!(
        "proper_factor_inputs {split_inputs} negative_jacobi_factor_inputs {negative_split_inputs}"
    );
}

fn main() {
    let mut args = std::env::args().skip(1);
    match (args.next().as_deref(), args.next()) {
        (None, None) => first_witness_report(),
        (Some("--window"), None) => window_report(),
        _ => {
            eprintln!("usage: characters [--window]");
            std::process::exit(2);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn first_character_can_give_either_gcd_outcome() {
        assert_eq!(first_witness(77), Some((2, 1, 1)));
        assert_eq!((local_sign(2, 7), local_sign(2, 11)), (1, -1));
        assert_eq!(first_witness(21), Some((2, 3, 1)));
        assert_eq!(first_witness(49), None);
    }

    #[test]
    fn multiplication_when_the_product_needs_256_bits() {
        let n = u128::MAX - 158;
        assert_eq!(mul_mod(n - 1, n - 2, n), 2);
        assert_eq!(power_mod(n - 1, u128::MAX, n), n - 1);
    }

    #[test]
    fn crt_local_hits_agree_with_direct_half_power_for_every_residue() {
        for (p, q) in [(3_u64, 7_u64), (5, 13), (7, 11), (13, 37)] {
            let n = u128::from(p) * u128::from(q);
            let g = gcd(u128::from(p - 1), u128::from(q - 1));
            for a in 0..n {
                let (minus, plus) = euler_gcds(a, n);
                for r in [p, q] {
                    let prime = u128::from(r);
                    assert_eq!(
                        local_euler_hit(a, g, r),
                        minus % prime == 0 || plus % prime == 0
                    );
                }
            }
        }
    }
}
