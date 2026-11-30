//! A bounded congruence-of-squares probe for odd 72–104-bit semiprimes.
use std::collections::BTreeMap;

const PRIMES: [u32; 25] = [
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97,
];
const MULTIPLIERS: [u32; 4] = [1, 3, 5, 190];
const COFACTOR_LIMIT: u128 = 16384;
const RADIUS: usize = 512;

#[derive(Default, Clone)]
struct Row {
    root: u128,
    square: u128,
    labels: Vec<i32>,
}

#[derive(Default)]
struct Counts {
    positions: u64,
    rows: u64,
    labels: u64,
    merges: u64,
    dependencies: u64,
}

fn gcd(mut x: u128, mut y: u128) -> u128 {
    while y != 0 {
        (x, y) = (y, x % y);
    }
    x
}

fn mul_mod(a: u128, b: u128, n: u128) -> u128 {
    if let Some(z) = a.checked_mul(b) {
        return z % n;
    }
    // Six 20-bit digits, high to low. For n < 2^105 each sum is <2^126.
    let mut v = 0;
    for shift in [100, 80, 60, 40, 20, 0] {
        v = ((v << 20) + a * ((b >> shift) & 0xfffff)) % n;
    }
    v
}

fn pow_mod(mut x: u128, mut e: u32, n: u128) -> u128 {
    let mut v = 1;
    while e != 0 {
        if e & 1 != 0 {
            v = mul_mod(v, x, n);
        }
        e >>= 1;
        if e != 0 {
            x = mul_mod(x, x, n);
        }
    }
    v
}

fn row(kn: u128, root: u128) -> Option<Row> {
    let x2 = root * root;
    let mut rem = x2.abs_diff(kn);
    if rem == 0 {
        return None;
    }
    let mut labels = Vec::new();
    let mut square = 1;
    if x2 < kn {
        labels.push(-1);
    }
    for p in PRIMES {
        let p128 = u128::from(p);
        let mut odd = false;
        while rem % p128 == 0 {
            odd = !odd;
            if !odd {
                square *= p128;
            }
            rem /= p128;
        }
        if odd {
            labels.push(p as i32);
        }
        if rem == 1 {
            break;
        }
    }
    if rem != 1 {
        let r = rem.isqrt();
        if r * r == rem {
            square *= r;
        } else if rem <= COFACTOR_LIMIT {
            labels.push(rem as i32);
        } else {
            return None;
        }
    }
    Some(Row {
        root,
        square,
        labels,
    })
}

fn collect(n: u128, multipliers: &[u32], radius: usize, counts: &mut Counts) -> Vec<Row> {
    let mut rows = Vec::new();
    for &k in multipliers {
        let kn = n * u128::from(k);
        let start = kn.isqrt() + 1;
        for offset in 0..radius {
            let d = offset as u128;
            for x in [Some(start + d), start.checked_sub(d + 1)]
                .into_iter()
                .flatten()
            {
                if x == 0 {
                    continue;
                }
                counts.positions += 1;
                if let Some(r) = row(kn, x) {
                    rows.push(r);
                }
            }
        }
    }
    counts.rows = rows.len() as u64;
    rows
}

fn as_unit(base: i32, n: u128) -> u128 {
    if base == -1 {
        n - 1
    } else {
        base as u128 % n
    }
}

// Eager identification uses only labels actually occurring in this stream.
// The neutral image is suppressed in the parity matrix. On an injective
// label set we keep original roots and labels, since odd powering preserves
// the CRT signs of every original square dependency.
struct Projection {
    columns: BTreeMap<i32, Option<usize>>,
    images: Vec<u128>,
    exponent: u32,
}

fn project(rows: &[Row], n: u128, e: u32, counts: &mut Counts) -> Projection {
    let mut columns: BTreeMap<i32, Option<usize>> = BTreeMap::new();
    for row in rows {
        for &b in &row.labels {
            columns.insert(b, None);
        }
    }
    counts.labels = columns.len() as u64;
    let mut images = Vec::new();
    let mut lookup = BTreeMap::new();
    for (&b, col) in &mut columns {
        let v = pow_mod(as_unit(b, n), e, n);
        if v == 1 {
            counts.merges += 1;
            continue;
        }
        if let Some(&id) = lookup.get(&v) {
            *col = Some(id);
            counts.merges += 1;
        } else {
            let id = images.len();
            images.push(v);
            lookup.insert(v, id);
            *col = Some(id);
        }
    }
    let mut exponent = e;
    if e > 1 && counts.merges == 0 {
        exponent = 1;
        for (&b, &id) in &columns {
            images[id.unwrap()] = as_unit(b, n);
        }
    }
    Projection {
        columns,
        images,
        exponent,
    }
}

type Bits = Vec<u64>;
fn toggle(bits: &mut [u64], i: usize) {
    bits[i / 64] ^= 1 << (i % 64);
}
fn xor(a: &mut [u64], b: &[u64]) {
    for (x, y) in a.iter_mut().zip(b) {
        *x ^= *y;
    }
}
fn leading(bits: &[u64]) -> Option<usize> {
    bits.iter()
        .position(|&x| x != 0)
        .map(|i| i * 64 + bits[i].trailing_zeros() as usize)
}

fn extract(rows: &[Row], used: &[u64], pr: &Projection, n: u128) -> u128 {
    let (mut left, mut right) = (1, 1);
    let mut parity = vec![false; pr.images.len()];
    for (i, r) in rows.iter().enumerate() {
        if used[i / 64] & (1 << (i % 64)) == 0 {
            continue;
        }
        left = mul_mod(left, pow_mod(r.root % n, pr.exponent, n), n);
        right = mul_mod(right, pow_mod(r.square % n, pr.exponent, n), n);
        for &b in &r.labels {
            if let Some(col) = pr.columns[&b] {
                if parity[col] {
                    right = mul_mod(right, pr.images[col], n);
                }
                parity[col] = !parity[col];
            }
        }
    }
    assert!(parity.iter().all(|v| !v));
    assert_eq!(mul_mod(left, left, n), mul_mod(right, right, n));
    for delta in [left.abs_diff(right), (left + right) % n] {
        let g = gcd(n, delta);
        if 1 < g && g < n {
            return g;
        }
    }
    0
}

fn solve(n: u128, rows: &[Row], e: u32, counts: &mut Counts) -> u128 {
    let pr = project(rows, n, e, counts);
    let mut pivots: Vec<Option<(Bits, Bits)>> = vec![None; pr.images.len()];
    for (rno, r) in rows.iter().enumerate() {
        let mut active = vec![0; pr.images.len().div_ceil(64)];
        let mut used = vec![0; rows.len().div_ceil(64)];
        toggle(&mut used, rno);
        for b in &r.labels {
            if let Some(col) = pr.columns[b] {
                toggle(&mut active, col);
            }
        }
        loop {
            match leading(&active) {
                Some(c) => match &pivots[c] {
                    Some((v, u)) => {
                        xor(&mut active, v);
                        xor(&mut used, u);
                    }
                    None => {
                        pivots[c] = Some((active, used));
                        break;
                    }
                },
                None => {
                    counts.dependencies += 1;
                    let g = extract(rows, &used, &pr, n);
                    if g != 0 {
                        return g;
                    }
                    break;
                }
            }
        }
    }
    0
}

#[no_mangle]
pub unsafe extern "C" fn solver_split(hi: u64, lo: u64, e: u32, stats: *mut u64) -> u64 {
    let n = (u128::from(hi) << 64) | u128::from(lo);
    assert!(n > 1 && n % 2 == 1 && n < (1 << 105) && [1, 63, 45045].contains(&e));
    let mut c = Counts::default();
    let rows = collect(n, &MULTIPLIERS, RADIUS, &mut c);
    let g = solve(n, &rows, e, &mut c);
    unsafe {
        std::slice::from_raw_parts_mut(stats, 5).copy_from_slice(&[
            c.positions,
            c.rows,
            c.labels,
            c.merges,
            c.dependencies,
        ]);
    }
    if g == 0 {
        0
    } else {
        g.min(n / g) as u64
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn strict_mixed_witness() {
        let r = row(190 * 2701, 717).unwrap();
        assert_eq!(r.labels, vec![29, 31]);
        assert_eq!(
            solve(2701, std::slice::from_ref(&r), 1, &mut Counts::default()),
            0
        );
        assert_eq!(solve(2701, &[r], 3, &mut Counts::default()), 37);
    }
    #[test]
    fn signed_rows_and_extracted_factors() {
        for n in [91, 143, 391, 2701, 3233] {
            let rows = collect(n, &[1, 3, 5, 190], 30, &mut Counts::default());
            assert!(rows.iter().any(|r| r.labels.contains(&-1)));
            for r in &rows {
                let rhs = r
                    .labels
                    .iter()
                    .fold(r.square * r.square % n, |v, b| v * as_unit(*b, n) % n);
                assert_eq!(r.root * r.root % n, rhs);
            }
            for e in [1, 3, 63, 45045] {
                let g = solve(n, &rows, e, &mut Counts::default());
                assert!(g == 0 || g > 1 && g < n && n % g == 0);
            }
        }
    }
}
