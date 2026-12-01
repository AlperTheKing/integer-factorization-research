//! Finite verifier for a sufficient cofactor rejection condition.
const SMALL: [u64; 6] = [2, 3, 5, 7, 11, 13];
const MAX_SCORE: usize = 255;
const LIMIT: u64 = 10_000;
const PRODUCT_CAP: u64 = 4_096;

#[derive(Clone, Copy)]
struct Poly {
    a: i64,
    b: i64,
    c: i64,
}
impl Poly {
    fn at(&self, x: i64) -> i64 {
        2 * self.a * x * x + 2 * self.b * x + self.c
    }
}
#[derive(Clone, Copy)]
struct Prime {
    p: u64,
    weight: usize,
}

// Nearest integer to log2(n), exactly, for this u64 corpus (n<2^62).
fn weight(n: u64) -> usize {
    assert!(n > 0 && n < 1 << 62);
    let b = n.ilog2();
    (b + u32::from(u128::from(n) * u128::from(n) >= (1u128 << (2 * b + 1)))) as usize
}
fn prime(n: u64) -> bool {
    n >= 2 && (2..=n.isqrt()).all(|d| n % d != 0)
}
fn scored(poly: Poly) -> Vec<Prime> {
    (17..=97)
        .filter(|&p| prime(p) && poly.a as u64 % p != 0)
        .filter(|&p| (0..p as i64).any(|x| poly.at(x) % p as i64 == 0))
        .map(|p| Prime {
            p,
            weight: weight(p),
        })
        .collect()
}
fn small_removed(mut n: u64) -> u64 {
    assert!(n > 0);
    for p in SMALL {
        while n % p == 0 {
            n /= p;
        }
    }
    n
}
struct Bounds {
    radical: Vec<u64>,
    cap: u64,
}
impl Bounds {
    fn new(fb: &[Prime], cap: u64) -> Self {
        assert!(cap > 1);
        let mut radical = vec![1u64; MAX_SCORE + 1];
        for info in fb {
            let w = info.weight;
            let upper = ((1u64 << (2 * w + 1)) - 1).isqrt();
            assert!(upper >= info.p);
            for score in (w..=MAX_SCORE).rev() {
                let product = radical[score - w].saturating_mul(upper).min(cap);
                radical[score] = radical[score].max(product);
            }
        }
        Self { radical, cap }
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Decision {
    Reject,
    Possible,
    Exception,
    UnknownScore,
    Capped,
}
// 'score' must be independently known to upper-bound every scored distinct hit.
fn classify(q: u128, score: Option<u8>, exception: bool, limit: u64, bounds: &Bounds) -> Decision {
    assert!(q > 0 && limit > 0);
    if exception {
        return Decision::Exception;
    }
    let Some(s) = score else {
        return Decision::UnknownScore;
    };
    if s == u8::MAX {
        return Decision::UnknownScore;
    }
    let product = bounds.radical[usize::from(s)];
    if product == bounds.cap {
        return Decision::Capped;
    }
    if u128::from(product) < q.div_ceil(u128::from(limit)) {
        Decision::Reject
    } else {
        Decision::Possible
    }
}
fn label(mut q: u64, fb: &[Prime], a: u64) -> u64 {
    let mut remove = |p: u64| {
        while q % p == 0 {
            q /= p;
        }
    };
    for p in fb {
        remove(p.p);
    }
    remove(a);
    q
}
fn legacy_log(q: u64) -> i32 {
    let b = q.ilog2() as i32;
    b + i32::from(b >= 3 && (q >> (b - 3)) & 7 >= 4)
}

#[derive(Clone, Copy, Default)]
struct Mark {
    score: Option<u8>,
    exception: bool,
}
fn mark(poly: Poly, fb: &[Prime], first: i64, last: i64) -> Vec<Mark> {
    let mut rows = vec![
        Mark {
            score: Some(0),
            exception: false
        };
        (last - first + 1) as usize
    ];
    // All modular marks come directly from polynomial roots on the finite interval.
    for info in fb {
        for z in 0..info.p as i64 {
            if poly.at(z) % (info.p as i64) != 0 {
                continue;
            }
            let start = (z - first).rem_euclid(info.p as i64) as usize;
            for ix in (start..rows.len()).step_by(info.p as usize) {
                rows[ix].score = rows[ix]
                    .score
                    .and_then(|s| s.checked_add(info.weight as u8));
            }
            for t in 0..info.p as i64 {
                let lift = z + info.p as i64 * t;
                let square = (info.p * info.p) as i64;
                if poly.at(lift) % square != 0 {
                    continue;
                }
                let start = (lift - first).rem_euclid(square) as usize;
                for ix in (start..rows.len()).step_by(square as usize) {
                    rows[ix].exception = true;
                }
            }
        }
    }
    for z in 0..poly.a {
        if poly.at(z) % poly.a == 0 {
            let start = (z - first).rem_euclid(poly.a) as usize;
            for ix in (start..rows.len()).step_by(poly.a as usize) {
                rows[ix].exception = true;
            }
        }
    }
    rows
}
fn main() {
    let polys = [
        Poly {
            a: 43,
            b: 1,
            c: 17i64.pow(6),
        },
        Poly {
            a: 37,
            b: 11,
            c: 5_079_763,
        },
        Poly {
            a: 67,
            b: 13,
            c: -12_864_731,
        },
    ];
    let (first, last) = (-1024i64, 1024i64);
    println!(
        "family\tpoints\teligible\tcertified_rejects\tfalse_rejects\tpossible\texceptions\tcapped\tlegacy_lost_eligible"
    );
    for (index, poly) in polys.into_iter().enumerate() {
        let fb = scored(poly);
        let bounds = Bounds::new(&fb, PRODUCT_CAP);
        let marks = mark(poly, &fb, first, last);
        let (
            mut points,
            mut eligible,
            mut rejects,
            mut false_rejects,
            mut possible,
            mut exceptions,
            mut capped,
            mut lost,
        ) = (0, 0, 0, 0, 0, 0, 0, 0);
        for (ix, m) in marks.iter().enumerate() {
            let x = first + ix as i64;
            let orig = poly.at(x).unsigned_abs();
            if orig == 0 {
                continue;
            }
            let q = small_removed(orig);
            let distinct_score: usize = fb.iter().filter(|p| q % p.p == 0).map(|p| p.weight).sum();
            assert_eq!(m.score, Some(distinct_score as u8));
            let needs_exception = q % poly.a as u64 == 0 || fb.iter().any(|p| q % (p.p * p.p) == 0);
            assert_eq!(m.exception, needs_exception);
            let cofactor = label(q, &fb, poly.a as u64);
            let ok = cofactor <= LIMIT;
            points += 1;
            eligible += i32::from(ok);
            let decision = classify(q.into(), m.score, m.exception, LIMIT, &bounds);
            match decision {
                Decision::Reject => {
                    rejects += 1;
                    false_rejects += i32::from(ok);
                }
                Decision::Possible => possible += 1,
                Decision::Exception => exceptions += 1,
                Decision::Capped => capped += 1,
                Decision::UnknownScore => unreachable!(),
            }
            let legacy = legacy_log(q) - distinct_score as i32 > weight(LIMIT) as i32 + 3;
            lost += i32::from(legacy && ok);
            assert_ne!(
                classify(q.into(), None, false, LIMIT, &bounds),
                Decision::Reject
            );
            assert_eq!(
                classify(q.into(), Some(u8::MAX), false, LIMIT, &bounds),
                Decision::UnknownScore
            );
            let padded = m.score.and_then(|s| s.checked_add(4));
            if classify(q.into(), padded, m.exception, LIMIT, &bounds) == Decision::Reject {
                assert!(!ok);
            }
            if index == 0 && x == 0 {
                assert_eq!((q, cofactor, distinct_score), (17u64.pow(6), 1, 4));
                assert!(legacy);
                assert_eq!(decision, Decision::Exception);
            }
        }
        assert!(rejects > 0 && false_rejects == 0);
        println!(
            "{index}\t{points}\t{eligible}\t{rejects}\t{false_rejects}\t{possible}\t{exceptions}\t{capped}\t{lost}"
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // Post-strip witness values and observed guard fields from ../filter/cases.json.
    fn check_row(
        q: u128,
        hits: &[(u64, u32, u8)],
        outside: u64,
        limit: u64,
        guard_log: u8,
        guard_threshold: u8,
    ) {
        let mut residual = q;
        let mut score = 0u8;
        let mut square_exception = false;
        for &(p, multiplicity, weight) in hits {
            let prime = u128::from(p);
            square_exception |= q % (prime * prime) == 0;
            score += weight;
            for _ in 0..multiplicity {
                assert_eq!(residual % prime, 0);
                residual /= prime;
            }
            assert_ne!(residual % prime, 0);
        }
        assert_eq!(residual, u128::from(outside));
        assert!(outside <= limit);
        assert!(guard_log - score > guard_threshold);
        assert!(square_exception);
        // The exception must return before any score-table lookup.
        let unused = Bounds {
            radical: Vec::new(),
            cap: 1,
        };
        assert_eq!(
            classify(q, Some(score), square_exception, limit, &unused),
            Decision::Exception
        );
    }

    #[test]
    fn vo128_recorded_row_defers() {
        check_row(
            15_649_502_749,
            &[(23, 2, 7), (41, 1, 8), (239, 1, 12)],
            3019,
            7712,
            51,
            23,
        );
    }

    #[test]
    fn vo208_recorded_row_defers() {
        check_row(
            672_676_919_445_776_399_191,
            &[
                (73, 1, 6),
                (157, 1, 7),
                (353, 1, 8),
                (941, 2, 10),
                (2251, 1, 11),
            ],
            83_417,
            157_580,
            69,
            20,
        );
    }
}
