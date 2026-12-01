//! Offline classification of polynomial values. Input is a recorded, finite trace.
use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::env;
use std::fmt::Write as _;
use std::fs::{self, File};
use std::io::{self, BufRead, BufWriter, Write};

#[derive(Clone, Copy)]
struct Prime {
    p: u64,
    weight: u16,
}

fn prime_flags(n: usize) -> Vec<bool> {
    let mut flags = vec![true; n + 1];
    flags[0] = false;
    flags[1] = false;
    for p in 2..=n.isqrt() {
        if flags[p] {
            for i in (p * p..=n).step_by(p) {
                flags[i] = false;
            }
        }
    }
    flags
}

fn bytes(hex: &str, n: usize) -> Vec<u8> {
    assert_eq!(hex.len(), 2 * n);
    fn digit(b: u8) -> u8 {
        match b {
            b'0'..=b'9' => b - b'0',
            b'a'..=b'f' => b - b'a' + 10,
            _ => panic!("non-hex byte"),
        }
    }
    hex.as_bytes()
        .chunks_exact(2)
        .map(|pair| 16 * digit(pair[0]) + digit(pair[1]))
        .collect()
}

fn inverse(value: u64, modulus: u64) -> u64 {
    let (mut a, mut b) = (value as i64, modulus as i64);
    let (mut x, mut y) = (1i64, 0i64);
    while b != 0 {
        let t = a / b;
        (a, b) = (b, a - t * b);
        (x, y) = (y, x - t * y);
    }
    assert_eq!(a, 1);
    x.rem_euclid(modulus as i64) as u64
}

struct Poly {
    a: i128,
    b: i128,
    c: i128,
    m: usize,
}
impl Poly {
    fn value(&self, pos: usize) -> i128 {
        let x = pos as i128 - self.m as i128;
        x * (2 * self.a * x + 2 * self.b) + self.c
    }
    fn discriminant_mod(&self, p: u64) -> u64 {
        let modulus = p as i128;
        let (a, b, c) = (
            self.a.rem_euclid(modulus),
            self.b.rem_euclid(modulus),
            self.c.rem_euclid(modulus),
        );
        (b * b - 2 * a * c).rem_euclid(modulus) as u64
    }
    // Roots in position coordinates. The caller stores a single square root of B²-2AC.
    // A step of one denotes a polynomial that vanishes identically modulo p.
    fn roots(&self, p: u64, sqrt: u64) -> (u64, Vec<u64>) {
        let m = self.m as u64 % p;
        let modulus = p as i128;
        let norm = |x: i128| x.rem_euclid(modulus) as u64;
        if p == 2 {
            return if norm(self.c) == 0 {
                (1, vec![0])
            } else {
                (p, vec![])
            };
        }
        let a2 = norm(2 * self.a);
        let b = norm(self.b);
        if a2 == 0 {
            let b2 = 2 * b % p;
            if b2 == 0 {
                return if norm(self.c) == 0 {
                    (1, vec![0])
                } else {
                    (p, vec![])
                };
            }
            return (p, vec![(m + norm(-self.c) * inverse(b2, p)) % p]);
        }
        let inv = inverse(a2, p);
        let first = (m + ((sqrt + p - b) % p) * inv) % p;
        if sqrt == 0 {
            return (p, vec![first]);
        }
        let second = (m + ((2 * p - sqrt - b) % p) * inv) % p;
        assert_ne!(first, second);
        (p, vec![first, second])
    }
}

#[derive(Default)]
struct LabelCounts {
    points: u64,
    high: u64,
    capped: u64,
    residual: u64,
    reached: u64,
    stored: u64,
    low_repeat: u64,
    low_power_reaches: u64,
    low_all_reaches: u64,
    low_still_below: u64,
    low_wrapped: u64,
    small_alone: u64,
    a_alone: u64,
    small_and_a: u64,
}
impl LabelCounts {
    fn observe(
        &mut self,
        byte: u8,
        status: u8,
        unwrapped: u16,
        repeat_credit: u16,
        all_score: u16,
        small_gap: u16,
        a_credit: u16,
    ) {
        self.points += 1;
        let high = byte >= 128;
        self.high += u64::from(high);
        self.capped += u64::from(status & 1 != 0);
        self.residual += u64::from(status & 2 != 0);
        self.reached += u64::from(status & 32 != 0);
        self.stored += u64::from(status & 28 != 0);
        if !high {
            self.small_alone += u64::from(unwrapped < 128 && unwrapped + small_gap >= 128);
            self.a_alone += u64::from(unwrapped < 128 && unwrapped + a_credit >= 128);
            self.small_and_a +=
                u64::from(unwrapped < 128 && unwrapped + small_gap + a_credit >= 128);
            self.low_repeat += u64::from(repeat_credit > 0);
            if unwrapped >= 256 {
                self.low_wrapped += 1;
            } else if unwrapped + repeat_credit >= 128 {
                self.low_power_reaches += 1;
            } else if all_score >= 128 {
                self.low_all_reaches += 1;
            } else {
                self.low_still_below += 1;
            }
        }
    }
    fn write(&self, out: &mut impl Write, idx: usize, ord: usize, class: &str) -> io::Result<()> {
        writeln!(
            out,
            "{idx}\t{ord}\t{class}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            self.points,
            self.high,
            self.capped,
            self.residual,
            self.reached,
            self.stored,
            self.low_repeat,
            self.low_power_reaches,
            self.low_all_reaches,
            self.low_still_below,
            self.low_wrapped,
            self.small_alone,
            self.a_alone,
            self.small_and_a
        )
    }
}

fn main() -> io::Result<()> {
    let args: Vec<_> = env::args().collect();
    assert_eq!(
        args.len(),
        5,
        "grid bases.tsv eligible.tsv per_poly.tsv crosscheck-first|none (polys TSV on stdin)"
    );
    let crosscheck = match args[4].as_str() {
        "crosscheck-first" => true,
        "none" => false,
        _ => panic!("invalid check mode"),
    };
    let mut base_by_idx: BTreeMap<usize, Vec<Prime>> = BTreeMap::new();
    let base_text = fs::read_to_string(&args[1])?;
    let mut baselines = base_text.lines();
    assert_eq!(baselines.next(), Some("idx\tindex\tp\tweight"));
    for line in baselines {
        let v: Vec<usize> = line.split('\t').map(|s| s.parse().unwrap()).collect();
        let b = base_by_idx.entry(v[0]).or_default();
        if b.is_empty() && v[1] == 1 {
            b.push(Prime { p: 0, weight: 0 });
        }
        assert_eq!(b.len(), v[1]);
        b.push(Prime {
            p: v[2] as u64,
            weight: v[3] as u16,
        });
    }
    let mut out = BufWriter::new(File::create(&args[2])?);
    writeln!(out,"idx\tordinal\tpos\tclass\toutside\traw\tstatus\tnegative\texponents\tx_side\tpower_credit\tall_score")?;
    let mut per = BufWriter::new(File::create(&args[3])?);
    writeln!(per,"idx\tordinal\tclass\tpoints\thigh\tcapped\tresidual\treached\tstored\tlow_repeat\tlow_power_reaches\tlow_all_reaches\tlow_still_below\tlow_wrapped\tlow_small_only\tlow_a_only\tlow_small_and_a")?;
    let mut lines = io::stdin().lock().lines();
    let head = lines.next().expect("missing header")?;
    let columns: HashMap<_, _> = head
        .split('\t')
        .enumerate()
        .map(|(i, name)| (name, i))
        .collect();
    let mut roots: BTreeMap<usize, Vec<u64>> = BTreeMap::new();
    let mut seen = BTreeSet::new();
    let mut crosschecked = 0u64;
    let mut total = 0u64;
    let mut all_flags = Vec::new();
    for line in lines {
        let line = line?;
        let fields: Vec<_> = line.split('\t').collect();
        let field = |name: &str| fields[columns[name]];
        let num = |name: &str| field(name).parse::<usize>().unwrap();
        let integer = |name: &str| field(name).parse::<i128>().unwrap();
        let idx = num("idx");
        let ord = num("ordinal");
        assert!(seen.insert((idx, ord)));
        let poly = Poly {
            a: integer("a"),
            b: integer("b"),
            c: integer("c"),
            m: num("m"),
        };
        let w = num("w");
        let l1 = num("l1");
        let pmax = num("pmax");
        let start = num("sieve_start");
        assert_eq!(w, 2 * poly.m);
        assert!(poly.a > 0);
        assert_eq!(num("use_2lp"), 0);
        assert_eq!(l1, num("l2"));
        assert!(l1 < pmax * pmax);
        let raw = bytes(field("raw"), w);
        let para = bytes(field("para"), w);
        let tile = bytes(field("tile"), w);
        let status = bytes(field("status"), w);
        let base = &base_by_idx[&idx];
        assert_eq!(base.len(), num("fb_size"));
        assert_eq!(base.last().unwrap().p, pmax as u64);
        assert_eq!(base[1].p, 2);
        assert!(base[1..].windows(2).all(|pair| pair[0].p < pair[1].p));
        if all_flags.len() <= l1 {
            all_flags = prime_flags(l1);
        }
        let first = !roots.contains_key(&idx);
        let roots = roots.entry(idx).or_insert_with(|| {
            let mut r = vec![0; base.len()];
            for (i, p) in base.iter().enumerate().skip(1) {
                assert!(all_flags[p.p as usize]);
                let d = poly.discriminant_mod(p.p);
                r[i] = (0..=p.p / 2 + 1)
                    .find(|s| s * s % p.p == d)
                    .expect("nonsplit factor base prime");
            }
            r
        });
        let values: Vec<i128> = (0..w).map(|y| poly.value(y)).collect();
        let mut rem: Vec<u128> = values.iter().map(|n| n.unsigned_abs()).collect();
        let mut explicit = vec![0u16; w];
        let mut repeat = vec![0u16; w];
        let mut all = vec![0u16; w];
        let mut small = vec![0u16; w];
        let mut a_credit = vec![0u16; w];
        let mut a_factors = vec![0u8; base.len()];
        let mut a_rem = 2 * poly.a as u128;
        for (i, pr) in base.iter().enumerate().skip(1) {
            let p = pr.p as u128;
            assert_eq!(roots[i] * roots[i] % pr.p, poly.discriminant_mod(pr.p));
            while a_rem % p == 0 {
                a_factors[i] += 1;
                a_rem /= p;
            }
            let counted = i >= start && poly.a % p as i128 != 0;
            let (step, rr) = poly.roots(pr.p, roots[i]);
            for root in rr {
                for y in (root as usize..w).step_by(step as usize) {
                    if rem[y] == 0 {
                        continue;
                    }
                    assert_eq!(rem[y] % p, 0);
                    rem[y] /= p;
                    let mut e = 1u16;
                    while rem[y] % p == 0 {
                        e += 1;
                        rem[y] /= p;
                    }
                    let credit = e * (if p == 2 { 1 } else { pr.weight });
                    all[y] += credit;
                    if i < start {
                        small[y] += credit;
                    } else if !counted {
                        a_credit[y] += credit;
                    }
                    if counted {
                        let paid = if roots[i] == 0 { 2 } else { 1 };
                        explicit[y] += paid * pr.weight;
                        repeat[y] += e.saturating_sub(paid) * pr.weight;
                    }
                }
            }
        }
        assert_eq!(a_rem, 1);
        if crosscheck && first {
            let primes: Vec<u128> = (2..=pmax)
                .filter(|&p| all_flags[p])
                .map(|p| p as u128)
                .collect();
            for (n, &expected) in values.iter().zip(&rem) {
                let mut v = n.unsigned_abs();
                for p in &primes {
                    if v <= 1 {
                        break;
                    }
                    while v % p == 0 {
                        v /= p;
                    }
                }
                assert_eq!(v, expected);
                crosschecked += 1;
            }
        }
        let mut counts: [LabelCounts; 4] = Default::default();
        let mut high_count = 0;
        for y in 0..w {
            let q = rem[y];
            let flags = status[y];
            let score = para[y] as u16 + tile[y] as u16 + explicit[y];
            let all_score = para[y] as u16 + all[y];
            let v = values[y];
            if v != 0 {
                assert_eq!(raw[y], score as u8, "score mismatch at {idx}/{ord}/{y}");
            }
            let high = raw[y] >= 128;
            let capped = high && high_count < num("cap");
            assert_eq!(capped, flags & 1 != 0);
            high_count += usize::from(high);
            assert!(flags & 2 == 0 || capped);
            assert!(flags & 32 == 0 || flags & 2 != 0);
            assert!(flags & 28 == 0 || flags & 32 != 0);
            let class = if q == 1 {
                0
            } else if q > 1 && q <= l1 as u128 && all_flags[q as usize] {
                1
            } else if q == 0 {
                3
            } else {
                2
            };
            if flags & 28 != 0 {
                assert_eq!(
                    flags & 28,
                    match class {
                        0 => 4,
                        1 => 8,
                        _ => panic!("ineligible stored row"),
                    }
                );
            }
            counts[class].observe(
                raw[y],
                flags,
                score,
                repeat[y],
                all_score,
                small[y].saturating_sub(tile[y] as u16),
                a_credit[y],
            );
            if class < 2 {
                let mut remaining = v.unsigned_abs();
                let mut exponents = String::new();
                for (i, pr) in base.iter().enumerate().skip(1) {
                    let p = pr.p as u128;
                    let mut e = a_factors[i];
                    while remaining % p == 0 {
                        e += 1;
                        remaining /= p;
                    }
                    if e > 0 {
                        if !exponents.is_empty() {
                            exponents.push(',');
                        }
                        write!(&mut exponents, "{p}^{e}").unwrap();
                    }
                }
                assert_eq!(remaining, q);
                let x_side = 2 * poly.a * (y as i128 - poly.m as i128) + poly.b;
                writeln!(out,"{idx}\t{ord}\t{y}\t{}\t{q}\t{}\t{flags}\t{}\t{exponents}\t{x_side}\t{}\t{all_score}",if class==0 {"full"} else {"1lp"},raw[y],u8::from(v<0),repeat[y])?;
            }
        }
        for (label, c) in ["full", "1lp", "other", "zero"].iter().zip(counts.iter()) {
            c.write(&mut per, idx, ord, label)?;
        }
        total += w as u64;
    }
    out.flush()?;
    per.flush()?;
    eprintln!(
        "polynomials={} coordinates={total} direct_rechecks={crosschecked}",
        seen.len()
    );
    Ok(())
}
