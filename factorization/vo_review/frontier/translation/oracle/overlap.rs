// Offline oracle for the archived, labelled polynomial streams. A lag is new minus old.
use std::io::{self, BufRead, BufWriter, Write};

#[derive(Clone, Copy)]
struct Poly {
    id: usize,
    ord: i32,
    family: i32,
    a: i128,
    b: i128,
    c: i128,
    m: i32,
    w: i32,
    start: usize,
}

#[derive(Clone, Copy)]
struct Prime {
    p: i32,
    weight: u8,
    roots: [i32; 2],
    count: usize,
}

fn power(mut a: i64, mut n: i32, p: i64) -> i32 {
    let mut b = 1;
    while n > 0 {
        if n & 1 == 1 {
            b = b * a % p;
        }
        a = a * a % p;
        n >>= 1;
    }
    b as i32
}

fn reduced(x: i128, p: i32) -> i32 {
    x.rem_euclid(i128::from(p)) as i32
}

fn prepare(poly: Poly, base: &[(i32, u8)], discriminant: &mut [Option<(i32, i32)>]) -> Vec<Prime> {
    let mut active = Vec::new();
    for (i, &(p, weight)) in base.iter().enumerate().skip(poly.start) {
        assert!(p > 2 && p < poly.w);
        let a = reduced(poly.a, p);
        if a == 0 {
            continue;
        }
        let b = reduced(poly.b, p);
        let d = (b * b - 2 * a * reduced(poly.c, p)).rem_euclid(p);
        let (old, s) = *discriminant[i].get_or_insert_with(|| {
            let s = (0..p)
                .find(|t| t * t % p == d)
                .expect("nonsplit prime in active base");
            (d, s)
        });
        assert_eq!(d, old);
        let inv = power(i64::from(2 * a), p - 2, i64::from(p));
        let root = |v: i32| (poly.m + (v - b) * inv).rem_euclid(p);
        let roots = [root(s), root(-s)];
        let count = roots
            .iter()
            .map(|r| (1 + (poly.w - 1 - r) / p) as usize)
            .sum();
        active.push(Prime {
            p,
            weight,
            roots,
            count,
        });
    }
    active
}

// At lag s-r+p*h, indices in the two progressions satisfy l=k+h.
fn add_pair(hist: &mut [i32], w: i32, p: i32, r: i32, s: i32, multiplicity: i32) {
    let left = 1 + (w - 1 - r) / p;
    let right = 1 + (w - 1 - s) / p;
    let mut j = (w - 1 + s - r + p * (1 - left)) as usize;
    for h in 1 - left..right {
        let n = left.min(right - h) - 0.max(-h);
        hist[j] += multiplicity * n;
        j += p as usize;
    }
}

fn overlap(old: &[Prime], new: &[Prime], w: i32) -> Vec<i32> {
    let mut hist = vec![0; (2 * w - 1) as usize];
    assert_eq!(old.len(), new.len());
    for (a, b) in old.iter().zip(new) {
        assert_eq!(a.p, b.p);
        if a.roots[0] == a.roots[1] {
            assert_eq!(b.roots[0], b.roots[1]);
            // Coincident lanes write twice; their common submultiset has two copies.
            add_pair(&mut hist, w, a.p, a.roots[0], b.roots[0], 2);
        } else {
            for &r in &a.roots {
                for &s in &b.roots {
                    add_pair(&mut hist, w, a.p, r, s, 1);
                }
            }
        }
    }
    hist
}

// Independent physical enumeration from Q(i-M) mod p, including orbit multiplicity.
fn physical(poly: Poly, p: i32) -> Vec<(i32, i32)> {
    let a = 2 * reduced(poly.a, p);
    let b = 2 * reduced(poly.b, p);
    let c = reduced(poly.c, p);
    let mut hits = Vec::new();
    for i in 0..p {
        let x = (i - poly.m).rem_euclid(p);
        if ((a * x + b) % p * x + c) % p == 0 {
            let copies = if (2 * a * x + b) % p == 0 { 2 } else { 1 };
            for j in (i..poly.w).step_by(p as usize) {
                hits.push((j, copies));
            }
        }
    }
    hits
}

fn literal(old: Poly, new: Poly, base: &[(i32, u8)], reflected: bool) -> Vec<i32> {
    let w = old.w;
    let mut hist = vec![0; (2 * w - 1) as usize];
    for &(p, _) in &base[old.start..] {
        if reduced(old.a, p) == 0 {
            continue;
        }
        let first = physical(old, p);
        let second = physical(new, p);
        for &(a, ac) in &first {
            for &(b, bc) in &second {
                let source = if reflected { w - 1 - a } else { a };
                hist[(w - 1 + b - source) as usize] += ac.min(bc);
            }
        }
    }
    hist
}

fn check_bytes(primes: &[Prime], w: usize, raw: &str, para: &str, tile: &str) {
    let mut sums = vec![0_u8; w];
    for b in primes {
        for r in b.roots {
            for i in (r as usize..w).step_by(b.p as usize) {
                sums[i] = sums[i].wrapping_add(b.weight);
            }
        }
    }
    for (i, score) in sums.into_iter().enumerate() {
        let byte = |s: &str| u8::from_str_radix(&s[2 * i..2 * i + 2], 16).unwrap();
        assert_eq!(
            score.wrapping_add(byte(para)).wrapping_add(byte(tile)),
            byte(raw)
        );
    }
}

fn best(hist: &[i32], w: i32, lim: i32) -> (i32, i32) {
    // Equal scores use the smallest absolute lag, then the lower signed lag.
    (-lim..=lim)
        .map(|d| (hist[(w - 1 + d) as usize], d))
        .max_by_key(|&(score, d)| (score, -d.abs(), -d))
        .unwrap()
}

fn main() {
    let mut out = BufWriter::new(io::stdout().lock());
    let mut base = vec![Vec::new(); 8];
    let mut disc = vec![vec![None; 500]; 8];
    let mut previous: Option<(Poly, Vec<Prime>)> = None;
    let mut audited = [false; 8];
    let mut score_grids = 0;
    let mode = std::env::args().nth(1).unwrap_or_else(|| "adjacent".into());
    assert!(["adjacent", "siblings", "pilot"].contains(&mode.as_str()));
    let sibling_mode = mode != "adjacent";
    let mut siblings: Vec<(Poly, Vec<Prime>, Vec<Prime>)> = Vec::new();
    if sibling_mode {
        writeln!(
            out,
            "idx\tfamily\tsource\ttarget\tbest_translation\tbest_reflection"
        )
        .unwrap();
    } else {
        writeln!(out,"idx\tordinal\tfamily\tall_marks\tramified_marks\ttransition\tshared_zero\tshared_512\tshift_512\tshared_full\tshift_full").unwrap();
    }
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let t: Vec<_> = line.split('\t').collect();
        let id: usize = t[1].parse().unwrap();
        if t[0] == "b" {
            assert_eq!(base[id].len(), t[2].parse::<usize>().unwrap());
            base[id].push((t[3].parse().unwrap(), t[4].parse().unwrap()));
            continue;
        }
        let poly = Poly {
            id,
            ord: t[2].parse().unwrap(),
            family: t[3].parse().unwrap(),
            a: t[4].parse().unwrap(),
            b: t[5].parse().unwrap(),
            c: t[6].parse().unwrap(),
            m: t[7].parse().unwrap(),
            w: t[8].parse().unwrap(),
            start: t[9].parse().unwrap(),
        };
        let active = prepare(poly, &base[id], &mut disc[id]);
        if t.len() > 10 {
            check_bytes(&active, poly.w as usize, t[10], t[11], t[12]);
            score_grids += 1;
        }
        if sibling_mode {
            if siblings
                .last()
                .is_some_and(|x| x.0.id != id || x.0.family != poly.family)
            {
                if mode == "pilot" {
                    return;
                }
                siblings.clear();
            }
            let mirror: Vec<Prime> = active
                .iter()
                .map(|b| {
                    let mut copy = *b;
                    copy.roots = b.roots.map(|r| (poly.w - 1 - r).rem_euclid(b.p));
                    copy
                })
                .collect();
            for (old, old_roots, reflected_roots) in &siblings {
                let forward = overlap(old_roots, &active, poly.w);
                let reflected = overlap(reflected_roots, &active, poly.w);
                if !audited[id] {
                    assert_eq!(literal(*old, poly, &base[id], false), forward);
                    assert_eq!(literal(*old, poly, &base[id], true), reflected);
                    audited[id] = true;
                }
                let max_forward = forward.iter().max().unwrap();
                let max_reflected = reflected.iter().max().unwrap();
                writeln!(
                    out,
                    "{id}\t{}\t{}\t{}\t{max_forward}\t{max_reflected}",
                    poly.family, old.ord, poly.ord
                )
                .unwrap();
            }
            siblings.push((poly, active, mirror));
            continue;
        }
        let all: usize = active.iter().map(|p| p.count).sum();
        let ram: usize = active
            .iter()
            .filter(|p| p.roots[0] == p.roots[1])
            .map(|p| p.count)
            .sum();
        write!(out, "{id}\t{}\t{}\t{all}\t{ram}", poly.ord, poly.family).unwrap();
        if let Some((prior, previous_roots)) = &previous {
            if prior.id == poly.id && prior.family == poly.family {
                assert_eq!(prior.ord + 1, poly.ord);
                assert_eq!(prior.a, poly.a);
                let hist = overlap(previous_roots, &active, poly.w);
                if !audited[id] {
                    assert_eq!(literal(*prior, poly, &base[id], false), hist);
                    audited[id] = true;
                }
                let (cap, lag) = best(&hist, poly.w, 512);
                let (full, d) = best(&hist, poly.w, poly.w - 1);
                assert!(full as usize <= all);
                writeln!(
                    out,
                    "\t1\t{}\t{cap}\t{lag}\t{full}\t{d}",
                    hist[(poly.w - 1) as usize]
                )
                .unwrap();
            } else {
                writeln!(out, "\t0\t0\t0\t0\t0\t0").unwrap();
            }
        } else {
            writeln!(out, "\t0\t0\t0\t0\t0\t0").unwrap();
        }
        previous = Some((poly, active));
    }
    assert!(audited.iter().all(|x| *x));
    assert_eq!(score_grids, 64);
}
