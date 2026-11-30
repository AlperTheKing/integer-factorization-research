//! Square-class labels from shared divisors of positive 64-bit residuals.
use std::collections::BTreeMap;
use std::io::{self, BufRead, Write};
use std::time::Instant;

extern "C" {
    fn cofactor_batch_gcd(values: *const u64, gcds: *mut u64, count: usize) -> i32;
}

fn gcd(mut a: u64, mut b: u64) -> u64 {
    if a == 0 || b == 0 { return a | b; }
    let zeros = (a | b).trailing_zeros();
    a >>= a.trailing_zeros();
    loop {
        b >>= b.trailing_zeros();
        if a > b { std::mem::swap(&mut a, &mut b); }
        b -= a;
        if b == 0 { return a << zeros; }
    }
}

fn square(n: u64) -> bool {
    let root = n.isqrt();
    root * root == n
}

fn batch_gcd(values: &[u64]) -> Vec<u64> {
    let mut divisors = vec![0; values.len()];
    // Buffers are disjoint, live until return, and have the same length.
    let status = unsafe { cofactor_batch_gcd(values.as_ptr(), divisors.as_mut_ptr(), values.len()) };
    assert_eq!(status, 0, "GMP batch tree allocation failed");
    divisors
}

fn shared_and_private(n: u64, overlap: u64) -> (u64, u64) {
    if overlap == 1 { return (1, n); }
    let mut private = n / overlap;
    loop {
        let common = gcd(private, overlap);
        if common == 1 { return (n / private, private); }
        private /= common;
    }
}

/// Each pending value and each absorbed input is a product of final atoms.
/// Splitting on a collision reduces the product of pending and stored values.
fn refine(mut pending: Vec<u64>) -> Vec<u64> {
    pending.sort_unstable_by(|a,b| b.cmp(a));
    pending.dedup();
    let mut atoms = Vec::new();
    while let Some(mut value) = pending.pop() {
        let mut i = 0;
        while value > 1 && i < atoms.len() {
            let atom = atoms[i];
            let d = gcd(value, atom);
            if d == 1 {
                i += 1;
            } else if d == atom {
                value /= atom;
                // The quotient may still share a proper divisor of this atom.
            } else {
                atoms.swap_remove(i);
                pending.push(d);
                pending.push(atom / d);
                if value != d { pending.push(value / d); }
                value = 1;
            }
        }
        if value > 1 { atoms.push(value); }
    }
    atoms.sort_unstable();
    atoms
}

fn odd_shared_atoms(shared: u64, atoms: &[u64]) -> Vec<u64> {
    if shared == 1 || square(shared) { return Vec::new(); }
    if atoms.binary_search(&shared).is_ok() { return vec![shared]; }
    let mut left = shared;
    let mut odd = Vec::new();
    for &atom in atoms {
        if left == 1 { break; }
        let mut parity = false;
        while left % atom == 0 {
            left /= atom;
            parity = !parity;
        }
        if parity && !square(atom) { odd.push(atom); }
    }
    assert_eq!(left, 1, "incomplete shared basis");
    odd
}

struct ResultRows {
    rows: Vec<(u64, Vec<u64>)>,
    shared_count: usize,
}

fn compute(mut values: Vec<u64>) -> ResultRows {
    assert!(!values.contains(&0), "residual must be positive");
    values.retain(|&x| x != 1);
    values.sort_unstable();
    values.dedup();
    let overlaps = batch_gcd(&values);
    let mut parts = Vec::with_capacity(values.len());
    let mut common = Vec::new();
    for (&n, g) in values.iter().zip(overlaps) {
        let (shared, private) = shared_and_private(n, g);
        if shared > 1 { common.push(shared); }
        parts.push((shared, private));
    }
    let shared_count = common.len();
    let atoms = refine(common);
    let mut cache = BTreeMap::new();
    let mut rows = Vec::with_capacity(values.len());
    for (n, (shared, private)) in values.into_iter().zip(parts) {
        let mut odd = cache.entry(shared).or_insert_with(|| odd_shared_atoms(shared, &atoms)).clone();
        if !square(private) {
            let pos = odd.partition_point(|&x| x < private);
            odd.insert(pos, private);
        }
        // Verify n = (product of the odd nonsquare labels) * s² exactly.
        // Each division is checked, so no multiplication can overflow.
        let mut quotient = n;
        for &atom in &odd {
            assert!(quotient % atom == 0);
            quotient /= atom;
        }
        assert!(square(quotient), "square-class reconstruction failed");
        rows.push((n, odd));
    }
    ResultRows { rows, shared_count }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut output = io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines() {
        let line = line?;
        let mut words = line.split_ascii_whitespace();
        let case: usize = words.next().ok_or("missing case number")?.parse()?;
        let values: Vec<u64> = words.map(|s| u64::from_str_radix(s.trim_start_matches("0x"),16))
                                    .collect::<Result<_,_>>()?;
        let start = Instant::now();
        let result = compute(values);
        let elapsed = start.elapsed().as_nanos();
        eprintln!("{} {} {} {}", case, elapsed, result.rows.len(), result.shared_count);
        for (n, odd) in result.rows {
            write!(output, "{case} {n:x}")?;
            for atom in odd { write!(output, " {atom:x}")?; }
            writeln!(output)?;
        }
    }
    output.flush()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;

    fn check_subsets(values: &[u64]) {
        let result = compute(values.to_vec());
        let by_value: BTreeMap<_,_> = result.rows.into_iter().collect();
        let labels: Vec<u64> = by_value.values().flatten().copied()
            .collect::<BTreeSet<_>>().into_iter().collect();
        for (i,&a) in labels.iter().enumerate() {
            assert!(!square(a));
            assert!(labels[..i].iter().all(|&b| gcd(a,b)==1));
        }
        for mask in 0..(1usize << values.len()) {
            let mut signature = BTreeSet::new();
            let mut product = 1_u128;
            for (i,&n) in values.iter().enumerate() {
                if mask & (1 << i) == 0 { continue; }
                product *= u128::from(n);
                for &a in by_value.get(&n).into_iter().flatten() {
                    if !signature.remove(&a) { signature.insert(a); }
                }
            }
            assert_eq!(signature.is_empty(), product.isqrt().pow(2)==product, "{values:?} {mask}");
        }
    }

    #[test]
    fn exhaustive_square_subsets() {
        check_subsets(&(1..=16).collect::<Vec<_>>());
        check_subsets(&[1,1,12,12,18,48,72,108,125,225,245,441]);
        check_subsets(&[15,21,35,105,143,169,77,187]);
    }

    #[test]
    fn shared_powers_full_overlap_and_private_composites() {
        assert_eq!(shared_and_private(2_u64.pow(40)*15,6),(2_u64.pow(40)*3,5));
        let result=compute(vec![1,1,77,77,75,12,49,121,1024,257*263]);
        let rows: BTreeMap<_,_>=result.rows.into_iter().collect();
        assert_eq!(rows[&(257*263)],vec![257*263]);
        assert_eq!(rows[&77],vec![7,11]);
        assert!(rows[&121].is_empty());
        assert_eq!(result.shared_count,6);
        assert!(compute(vec![1,1]).rows.is_empty());
        assert_eq!(compute(vec![77,77]).shared_count,0);
    }

    #[test]
    fn tree_agrees_with_direct_modular_products() {
        for n in 0..=70 {
            let mut values: Vec<_>=(0..n).map(|i| 15 + i*37).collect();
            values.extend([u64::MAX-2, u64::MAX]);
            for (i,&d) in batch_gcd(&values).iter().enumerate() {
                let v = u128::from(values[i]);
                let r = values.iter().enumerate().filter(|(j,_)| *j!=i)
                    .fold(1_u128, |p,(_,x)| p * u128::from(*x) % v);
                assert_eq!(d,gcd(values[i],r as u64));
            }
        }
        assert_eq!(batch_gcd(&[u64::MAX]),vec![1]);
        assert!(batch_gcd(&[]).is_empty());
    }
}
