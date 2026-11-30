// Scalar native power collector for the bounded, synthetic panel in cubic_protocol.md.
use std::collections::BTreeSet;
use std::io::{self, BufRead};
use std::sync::OnceLock;

const MULTIPLIERS: [u128; 8] = [1, 2, 3, 5, 7, 11, 13, 17];
const WIDTH: usize = 4096;
const BOUND: usize = 1021;

fn gcd(mut x: u128, mut y: u128) -> u128 {
    while y != 0 {
        (x, y) = (y, x % y);
    }
    x
}

fn mul_mod(mut x: u128, mut y: u128, n: u128) -> u128 {
    if let Some(v) = x.checked_mul(y) {
        return v % n;
    }
    let mut z = 0;
    while y > 0 {
        if y & 1 != 0 {
            z = (z + x) % n;
        }
        x = (x + x) % n;
        y >>= 1;
    }
    z
}

fn pow_mod(mut x: u128, mut e: u32, n: u128) -> u128 {
    let mut y = 1;
    while e > 0 {
        if e & 1 != 0 {
            y = mul_mod(y, x, n);
        }
        x = mul_mod(x, x, n);
        e >>= 1;
    }
    y
}

fn ceil_root(n: u128, d: u32) -> u128 {
    let mut lo = 0;
    let mut hi = 1u128 << (128 - n.leading_zeros()).div_ceil(d);
    while lo + 1 < hi {
        let mid = (lo + hi) / 2;
        if mid.pow(d) >= n {
            hi = mid;
        } else {
            lo = mid;
        }
    }
    hi
}

// Reverse lookup of x^d modulo p. Each x appears exactly once.
struct Local {
    p: u32,
    offsets: Vec<u16>,
    roots: Vec<u16>,
}

fn tables(d: u32, bound: usize) -> Vec<Local> {
    let mut out: Vec<Local> = vec![];
    for p in 2..=bound as u32 {
        if out
            .iter()
            .take_while(|r| r.p * r.p <= p)
            .any(|r| p % r.p == 0)
        {
            continue;
        }
        let mut offsets = vec![0u16; p as usize + 1];
        for x in 0..p {
            offsets[(x.pow(d) % p + 1) as usize] += 1;
        }
        for j in 1..offsets.len() {
            offsets[j] += offsets[j - 1];
        }
        let mut cursor = offsets.clone();
        let mut roots = vec![0u16; p as usize];
        for x in 0..p {
            let j = (x.pow(d) % p) as usize;
            roots[cursor[j] as usize] = x as u16;
            cursor[j] += 1;
        }
        out.push(Local { p, offsets, roots });
    }
    out
}

#[derive(Clone)]
struct Row {
    t: u128,
    negative: bool,
    powers: Vec<u8>,
}

#[derive(Default)]
struct Stats {
    smooth: usize,
    rows: usize,
    rank: usize,
    deps: usize,
    identities: usize,
    both_nonidentity: usize,
    single_splits: usize,
    mixed_splits: usize,
    factor: u128,
    first_at: usize,
    first_multiplier: u128,
}

struct Pivot {
    coeff: Vec<u8>,
    weights: Vec<u8>,
}

fn add_scaled(target: &mut [u8], source: &[u8], c: u8, d: u8) {
    for (a, b) in target.iter_mut().zip(source) {
        *a = (*a + c * b) % d;
    }
}

fn reduce(mut coeff: Vec<u8>, pivots: &mut [Option<Pivot>], rows: usize, d: u8) -> Option<Vec<u8>> {
    let mut weights = vec![0; rows];
    weights[rows - 1] = 1;
    for i in 0..coeff.len() {
        if coeff[i] == 0 {
            continue;
        }
        if let Some(pivot) = &pivots[i] {
            let c = d - coeff[i];
            add_scaled(&mut coeff, &pivot.coeff, c, d);
            add_scaled(&mut weights, &pivot.weights, c, d);
        } else {
            // The only nonunit pivot value here is zero. In F3, 2 is its own inverse.
            let inverse = coeff[i];
            for a in coeff.iter_mut().chain(&mut weights) {
                *a = (*a * inverse) % d;
            }
            pivots[i] = Some(Pivot { coeff, weights });
            return None;
        }
    }
    Some(weights)
}

fn dependency_root(n: u128, d: u32, base: &[Local], rows: &[Row], weights: &[u8]) -> (u128, u128) {
    let mut exps = vec![0u32; base.len()];
    let mut x = 1;
    let mut negatives = 0;
    for (row, &w) in rows.iter().zip(weights) {
        if w == 0 {
            continue;
        }
        x = mul_mod(x, pow_mod(row.t % n, w.into(), n), n);
        negatives += u32::from(row.negative) * u32::from(w);
        for (sum, &e) in exps.iter_mut().zip(&row.powers) {
            *sum += u32::from(w) * u32::from(e);
        }
    }
    assert!(d == 3 || negatives % 2 == 0);
    let mut y = if d == 3 && negatives % 2 == 1 {
        n - 1
    } else {
        1
    };
    for (r, e) in base.iter().zip(exps) {
        assert_eq!(e % d, 0);
        if e > 0 {
            y = mul_mod(y, pow_mod(r.p.into(), e / d, n), n);
        }
    }
    assert_eq!(pow_mod(x, d, n), pow_mod(y, d, n));
    (x, y)
}

fn proper(f: u128, n: u128) -> bool {
    1 < f && f < n
}

fn record(stats: &mut Stats, f: u128, n: u128, at: usize, k: u128) {
    if proper(f, n) && stats.factor == 0 {
        stats.factor = f;
        stats.first_at = at;
        stats.first_multiplier = k;
    }
}

fn extract(
    stats: &mut Stats,
    z: (u128, u128),
    lead: &mut Option<(u128, u128)>,
    n: u128,
    d: u32,
    at: usize,
    k: u128,
) {
    let (x, y) = z;
    let g = gcd(x.abs_diff(y), n);
    if proper(g, n) {
        stats.single_splits += 1;
        record(stats, g, n, at, k);
    } else if g == n {
        stats.identities += 1;
    } else {
        stats.both_nonidentity += 1;
        if d == 3 {
            if let Some((a, b)) = *lead {
                // Compare x/y both to a/b and to b/a.
                let gp = gcd(mul_mod(x, b, n).abs_diff(mul_mod(y, a, n)), n);
                let gm = gcd(mul_mod(x, a, n).abs_diff(mul_mod(y, b, n)), n);
                if proper(gp, n) || proper(gm, n) {
                    stats.mixed_splits += 1;
                    record(stats, if proper(gp, n) { gp } else { gm }, n, at, k);
                }
            } else {
                *lead = Some(z);
            }
        }
    }
}

fn search(
    n: u128,
    d: u32,
    base: &[Local],
    width: usize,
    multipliers: &[u128],
    stop: bool,
) -> Stats {
    assert!(n > 1 && n < 1u128 << 104 && (d == 2 || d == 3));
    let mut result = Stats::default();
    let mut seen = BTreeSet::new();
    let mut rows = vec![];
    let sign_columns = usize::from(d == 2);
    let mut pivots: Vec<Option<Pivot>> = (0..base.len() + sign_columns).map(|_| None).collect();
    let mut lead = None;
    for (ki, &k) in multipliers.iter().enumerate() {
        let kn = k * n;
        let center = ceil_root(kn, d);
        assert!(center > width as u128 / 2);
        let start = center - width as u128 / 2;
        let mut rest: Vec<u128> = (0..width)
            .map(|i| (start + i as u128).pow(d).abs_diff(kn))
            .collect();
        for r in base {
            let p = r.p as usize;
            let residue = (kn % p as u128) as usize;
            let t0 = (start % p as u128) as usize;
            for &x in &r.roots[r.offsets[residue] as usize..r.offsets[residue + 1] as usize] {
                let offset = (x as usize + p - t0) % p;
                for pos in (offset..width).step_by(p) {
                    let v = &mut rest[pos];
                    if *v == 0 {
                        continue;
                    }
                    while *v % p as u128 == 0 {
                        *v /= p as u128;
                    }
                }
            }
        }
        for (i, &residual) in rest.iter().enumerate() {
            if residual != 1 {
                continue;
            }
            let t = start + i as u128;
            let lhs = t.pow(d);
            let v = lhs.abs_diff(kn);
            result.smooth += 1;
            let at = ki * width + i + 1;
            let divisor = gcd(t, n);
            if divisor > 1 {
                record(&mut result, divisor, n, at, k);
                continue;
            }
            let common = gcd(lhs, v);
            if !seen.insert((lhs < kn, lhs / common, v / common)) {
                continue;
            }
            let mut rem = v;
            let mut powers = vec![0u8; base.len()];
            for (j, r) in base.iter().enumerate() {
                let p = u128::from(r.p);
                while rem % p == 0 {
                    powers[j] += 1;
                    rem /= p;
                }
                if rem == 1 {
                    break;
                }
            }
            assert_eq!(rem, 1);
            let mut coeff: Vec<u8> = powers.iter().map(|e| e % d as u8).collect();
            if d == 2 {
                coeff.push(u8::from(lhs < kn));
            }
            rows.push(Row {
                t,
                negative: lhs < kn,
                powers,
            });
            result.rows += 1;
            if let Some(w) = reduce(coeff, &mut pivots, rows.len(), d as u8) {
                result.deps += 1;
                let z = dependency_root(n, d, base, &rows, &w);
                extract(&mut result, z, &mut lead, n, d, at, k);
            } else {
                result.rank += 1;
            }
        }
        if stop && result.factor > 0 {
            break;
        }
    }
    result
}

static CUBE: OnceLock<Vec<Local>> = OnceLock::new();
#[no_mangle]
pub extern "C" fn cubic_prepare() {
    CUBE.get_or_init(|| tables(3, BOUND));
}

#[no_mangle]
pub extern "C" fn cubic_factor(hi: u64, lo: u64) -> u64 {
    let n = (u128::from(hi) << 64) | u128::from(lo);
    if !(1u128 << 71..1u128 << 104).contains(&n) || n & 1 == 0 {
        return 0;
    }
    let factor = search(
        n,
        3,
        CUBE.get_or_init(|| tables(3, BOUND)),
        WIDTH,
        &MULTIPLIERS,
        true,
    )
    .factor;
    if factor == 0 {
        return 0;
    }
    u64::try_from(factor.min(n / factor)).unwrap()
}

fn main() {
    let bases = [tables(2, BOUND), tables(3, BOUND)];
    println!("n_hex\tdegree\tcandidates\tsmooth\trows\trank\tnullity\tidentity\tnonidentity_both\tbasis_splits\tcombined_splits\tfactor_hex\tfirst_candidate\tfirst_k");
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        if line.is_empty() {
            continue;
        }
        let n = u128::from_str_radix(line.trim(), 16).unwrap();
        for d in 2..=3 {
            let s = search(n, d, &bases[d as usize - 2], WIDTH, &MULTIPLIERS, false);
            println!(
                "{n:x}\t{d}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{:x}\t{}\t{}",
                WIDTH * MULTIPLIERS.len(),
                s.smooth,
                s.rows,
                s.rank,
                s.deps,
                s.identities,
                s.both_nonidentity,
                s.single_splits,
                s.mixed_splits,
                s.factor,
                s.first_at,
                s.first_multiplier
            );
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn cubics_split_single_and_two_root_directions() {
        // 13^3−(2^3)=2189=11*199; a native cube on either side.
        let mut stats = Stats::default();
        let mut lead = None;
        extract(&mut stats, (13, 2), &mut lead, 2189, 3, 1, 1);
        assert_eq!(stats.factor, 11);
        // N=7*13, representatives with opposite orientations at 13.
        let roots: Vec<u128> = (2..91)
            .filter(|z| z * z * z % 91 == 1 && gcd(z - 1, 91) == 1)
            .collect();
        let mut s = Stats::default();
        let mut l = None;
        for r in roots {
            extract(&mut s, (r, 1), &mut l, 91, 3, 1, 1);
        }
        assert!(proper(s.factor, 91) && s.mixed_splits > 0);
    }
    #[test]
    fn two_rows_give_a_cube_root_and_factor() {
        // 2^3-143=-135 and 7^3-143=200. Their product is (-30)^3.
        let base = tables(3, 5);
        let rows = vec![
            Row {
                t: 2,
                negative: true,
                powers: vec![0, 3, 1],
            },
            Row {
                t: 7,
                negative: false,
                powers: vec![3, 0, 2],
            },
        ];
        assert_eq!(dependency_root(143, 3, &base, &rows, &[1, 1]), (14, 113));
        let s = search(143, 3, &base, 10, &[1], false);
        assert!(s.single_splits > 0 && s.factor == 11);
    }
    #[test]
    fn prime_roots_match_all_residues() {
        for d in 2..=3 {
            for r in tables(d, 131) {
                for y in 0..r.p {
                    let actual = &r.roots
                        [r.offsets[y as usize] as usize..r.offsets[y as usize + 1] as usize];
                    let expected: Vec<u16> = (0..r.p)
                        .filter(|x| x.pow(d) % r.p == y)
                        .map(|x| x as u16)
                        .collect();
                    assert_eq!(actual, expected);
                }
            }
        }
    }
}
