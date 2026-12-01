// Exact census of integral orthogonal pairs. The candidate generator takes only
// a vector A. Known small prime factors are used by the independent count oracle.
use std::collections::{BTreeMap, BTreeSet};

type Vec4 = [i32; 4];

fn gcd(mut a: i32, mut b: i32) -> i32 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a.abs()
}

fn dot(a: Vec4, b: Vec4) -> i32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

fn norm_vectors(n: i32) -> Vec<Vec4> {
    // Two disjoint coordinate pairs avoid four independent loops.
    let mut pairs = vec![Vec::new(); n as usize + 1];
    let lim = n.isqrt();
    for a in -lim..=lim {
        for b in -lim..=lim {
            let norm = a * a + b * b;
            if norm <= n {
                pairs[norm as usize].push((a, b));
            }
        }
    }
    let mut result = Vec::new();
    for k in 0..=n {
        for &(a, b) in &pairs[k as usize] {
            for &(c, d) in &pairs[(n - k) as usize] {
                result.push([a, b, c, d]);
            }
        }
    }
    result
}

fn parity_type(a: Vec4) -> usize {
    let odd = a.iter().filter(|x| **x % 2 != 0).count();
    assert!(odd == 1 || odd == 3);
    a.iter().position(|x| (x % 2 != 0) == (odd == 1)).unwrap()
}

// Imaginary coefficients of B conjugate(A); its real part is dot(A,B).
fn content(a: Vec4, b: Vec4, n: i32) -> i32 {
    let [s, x, y, z] = a;
    let [t, u, v, w] = b;
    let coords = [
        s * u - t * x - v * z + w * y,
        s * v - t * y - w * x + u * z,
        s * w - t * z - u * y + v * x,
    ];
    coords.into_iter().fold(n, gcd)
}

struct Operation {
    index: [usize; 4],
    sign: Vec4,
    skew: bool,
}

fn operations() -> Vec<Operation> {
    let mut result = Vec::new();
    for a in 0..4 {
        for b in 0..4 {
            for c in 0..4 {
                for d in 0..4 {
                    let index = [a, b, c, d];
                    if index.iter().copied().collect::<BTreeSet<_>>().len() != 4 {
                        continue;
                    }
                    for mask in 0..16 {
                        let sign =
                            std::array::from_fn(|i| if mask & (1 << i) == 0 { 1 } else { -1 });
                        let skew =
                            (0..4).all(|i| index[index[i]] == i && sign[index[i]] == -sign[i]);
                        result.push(Operation { index, sign, skew });
                    }
                }
            }
        }
    }
    assert_eq!(result.len(), 384);
    assert_eq!(result.iter().filter(|o| o.skew).count(), 12);
    result
}

fn proper(g: i32, n: i32) -> bool {
    1 < g && g < n
}

fn prime(x: i32) -> bool {
    x >= 2 && (2..=x.isqrt()).all(|d| x % d != 0)
}

fn check(p: i32, q: i32, ops: &[Operation]) {
    let n = p * q;
    let vectors = norm_vectors(n);
    assert_eq!(vectors.len() as i32, 8 * (p + 1) * (q + 1));
    // An independent pair need not be perpendicular; include the real coefficient.
    for &a in vectors.iter().take(3) {
        let hits = vectors
            .iter()
            .filter(|&&b| proper(gcd(content(a, b, n), dot(a, b)), n))
            .count();
        assert_eq!(hits as i32, 8 * (p + q));
    }
    let mut max_twins = 0;
    let mut min_proper = usize::MAX;
    let mut minimum = (1usize, 1usize);
    let mut counts = BTreeMap::<i32, i64>::new();
    let mut any_skew = 0;
    let mut any_signed = 0;
    // The orbit test may stop once both existential predicates have witnesses.
    for &a in &vectors {
        let mut local = [0usize; 4];
        let first_is_orderly = parity_type(a) == 0;
        for &b in &vectors {
            if dot(a, b) != 0 {
                continue;
            }
            let g = content(a, b, n);
            let index = [1, p, q, n].iter().position(|&d| d == g).unwrap();
            local[index] += 1;
            if first_is_orderly && parity_type(b) == 1 {
                *counts.entry(g).or_default() += 1;
            }
        }
        assert_eq!(local[3], 6);
        assert!(local.iter().all(|v| *v <= 6));
        assert!(local[1] >= 4 && local[2] >= 4);
        let available = local.iter().sum::<usize>();
        let useful = local[1] + local[2];
        assert!(5 * useful >= 2 * available);
        if p % 4 == 3 && q % 4 == 3 {
            assert_eq!(local, [6, 6, 6, 6]);
        }
        max_twins = max_twins.max(available);
        min_proper = min_proper.min(useful);
        if useful * minimum.1 < minimum.0 * available {
            minimum = (useful, available);
        }
        let mut skew_hit = false;
        let mut any_hit = false;
        for op in ops {
            if (op.skew && skew_hit) || (!op.skew && any_hit) {
                continue;
            }
            let b = std::array::from_fn(|i| op.sign[i] * a[op.index[i]]);
            if dot(a, b) == 0 && proper(content(a, b, n), n) {
                any_hit = true;
                skew_hit |= op.skew;
            }
        }
        any_skew += usize::from(skew_hit);
        any_signed += usize::from(any_hit);
    }
    let count_norm = |r: i32, right: bool| -> i64 {
        i64::from(if right {
            r + 1
        } else if r % 4 == 1 {
            r - 1
        } else {
            r + 1
        })
    };
    for d in [1, p, q, n] {
        let expected = 4 * count_norm(p, d % p == 0) * count_norm(q, d % q == 0);
        assert_eq!(
            counts.get(&d).copied().unwrap_or_default(),
            expected,
            "N={n}, content={d}"
        );
    }
    let twins: i64 = counts.values().sum();
    let splits = counts[&p] + counts[&q];
    assert_eq!(
        2 * i64::from(n) * splits,
        twins * i64::from(n - i32::from(p % 4 == 1 && q % 4 == 1))
    );
    if p % 4 == 3 && q % 4 == 3 {
        assert_eq!(any_skew, 0);
    }
    println!(
        "{n}\t{p}\t{q}\t{}\t{twins}\t{splits}\t{any_skew}\t{any_signed}\t{min_proper}\t{max_twins}\t{}\t{}",
        vectors.len(), minimum.0, minimum.1
    );
}

// A separate fixed-start check on squarefree norms with three and four factors.
fn squarefree_check(primes: &[i32]) {
    let n = primes.iter().product();
    let vectors = norm_vectors(n);
    let all_inert = primes.iter().all(|r| r % 4 == 3);
    let mut divisors = vec![1];
    for prime in primes {
        let added: Vec<_> = divisors.iter().map(|d| d * prime).collect();
        divisors.extend(added);
    }
    let mut tested = 0;
    let step = vectors.len().div_ceil(64);
    for &a in vectors.iter().step_by(step) {
        let mut local = BTreeMap::<i32, usize>::new();
        for &b in &vectors {
            if dot(a, b) == 0 {
                *local.entry(content(a, b, n)).or_default() += 1;
            }
        }
        for &g in &divisors {
            let count = local.get(&g).copied().unwrap_or_default();
            let possible_exclusions = primes
                .iter()
                .filter(|&&r| (n / g) % r == 0 && r % 4 == 1)
                .count();
            assert!(count <= 6 && count >= 6usize.saturating_sub(2 * possible_exclusions));
            if all_inert {
                assert_eq!(count, 6);
            }
        }
        tested += 1;
    }
    eprintln!(
        "squarefree_norm={n} fixed_starts={tested} divisors={}",
        divisors.len()
    );
}

// Signed coordinate symmetries preserve the two rulings or exchange them.
fn no_permutation_witness(ops: &[Operation]) {
    let n = 50_233;
    let vectors = norm_vectors(n);
    let mut canonical = BTreeSet::new();
    for a in &vectors {
        let mut sorted = a.map(i32::abs);
        sorted.sort_unstable();
        canonical.insert(sorted);
    }
    for &a in &canonical {
        for op in ops {
            let b = std::array::from_fn(|i| op.sign[i] * a[op.index[i]]);
            if dot(a, b) == 0 {
                let conjugate = |[s, i, j, k]: Vec4| [s, -i, -j, -k];
                assert!(!proper(content(a, b, n), n));
                assert!(!proper(content(conjugate(a), conjugate(b), n), n));
            }
        }
    }
    assert_eq!(vectors.len(), 405504);
    eprintln!("signed_obstruction_norm={n} all_vectors={} signed_permutation_orbits={} both_contents_checked=true",vectors.len(),canonical.len());
}

fn main() {
    let ops = operations();
    println!(
        "n\tp\tq\tsingle_vectors\torderly_twins\tproper_content\tseeds_skew_hit\tseeds_signed_hit\tmin_fixed_proper\tmax_fixed_twins\tmin_fraction_numerator\tmin_fraction_denominator"
    );
    for p in (3..=13).step_by(2).filter(|&x| prime(x)) {
        for q in ((p + 2)..=(200 / p)).step_by(2).filter(|&x| prime(x)) {
            check(p, q, &ops);
        }
    }
    // A fixed extra case with both prime factors congruent to -1 modulo 24.
    check(23, 47, &ops);
    no_permutation_witness(&ops);
    for primes in [&[3, 5, 7][..], &[3, 7, 11], &[3, 5, 7, 11], &[3, 7, 11, 19]] {
        squarefree_check(primes);
    }
}
