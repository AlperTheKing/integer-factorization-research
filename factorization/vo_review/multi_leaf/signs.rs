//! Exact sign-span counts on the fixed small square-congruence experiment.
use std::env;
use std::fs;

fn residue(decimal: &str, prime: u64) -> u64 {
    assert!(!decimal.is_empty());
    decimal.bytes().fold(0, |rem, digit| {
        assert!(digit.is_ascii_digit());
        (rem * 10 + u64::from(digit - b'0')) % prime
    })
}

fn extend(span: u16, row: usize) -> u16 {
    let mut result = span;
    for mask in 0..16 {
        if span & (1 << mask) != 0 {
            result |= 1 << (mask ^ row);
        }
    }
    result
}

fn classes(k: usize, span: u16) -> usize {
    let mut columns = [0u16; 4];
    for mask in 0..16 {
        if span & (1 << mask) != 0 {
            for (j, c) in columns.iter_mut().take(k).enumerate() {
                if mask & (1 << j) != 0 {
                    *c |= 1 << mask;
                }
            }
        }
    }
    (0..k).filter(|&j| !columns[..j].contains(&columns[j])).count()
}

// Inclusion-exclusion over collisions between pairs of prime columns.
fn favorable(k: usize, span: u16, draws: u32) -> i64 {
    let mut pairs = Vec::new();
    for i in 0..k {
        for j in 0..i {
            pairs.push((1 << i) | (1 << j));
        }
    }
    let mut total = 0;
    for edges in 0usize..(1 << pairs.len()) {
        let compatible = (0u32..16).filter(|mask| {
            span & (1 << mask) != 0 && pairs.iter().enumerate().all(|(edge, pair)| {
                edges & (1 << edge) == 0 || (mask & pair).count_ones() != 1
            })
        }).count() as i64;
        let count = compatible.pow(draws);
        if edges.count_ones() % 2 == 0 { total += count; } else { total -= count; }
    }
    total
}

// Direct enumeration for the small complete subspace census.
fn enumerate(k: usize, source: u16, seen: u16, remaining: u32) -> i64 {
    if remaining == 0 {
        return i64::from(classes(k, seen) == k);
    }
    (0..16).filter(|m| source & (1 << m) != 0)
        .map(|m| enumerate(k, source, extend(seen, m), remaining - 1)).sum()
}

fn census() {
    println!("k\tspan_bits\trank\tblocks\tdraws\tfavorable\tordered_draws");
    for k in [3,4] {
        let generators = (0..(1 << k)).step_by(2);
        let mut spans = vec![1u16];
        for row in generators {
            for index in 0..spans.len() {
                let s = extend(spans[index], row);
                if !spans.contains(&s) { spans.push(s); }
            }
        }
        assert_eq!(spans.len(), if k == 3 { 5 } else { 16 });
        spans.sort_unstable();
        for s in spans {
            let size = s.count_ones();
            for draws in 1..=4 {
                let hits = favorable(k, s, draws);
                assert_eq!(hits, enumerate(k, s, 1, draws));
                println!("{k}\t{s}\t{}\t{}\t{draws}\t{hits}\t{}",size.ilog2(),classes(k,s),size.pow(draws));
            }
        }
    }
}

fn main() {
    let args: Vec<_> = env::args().collect();
    if args.len() == 2 && args[1] == "--census" {
        census();
        return;
    }
    assert_eq!(args.len(), 3, "signs <fixture manifest> <observed dependencies>");
    let fixtures = fs::read_to_string(&args[1]).unwrap();
    let mut factors = Vec::new();
    for line in fixtures.lines().skip(1) {
        let fields: Vec<_> = line.split('\t').collect();
        let k = fields[2].parse::<usize>().unwrap();
        assert_eq!(fields[0].parse::<usize>().unwrap(), factors.len());
        assert!(k == 3 || k == 4);
        let primes: Vec<_> = fields[4..4+k].iter().map(|p| p.parse::<u64>().unwrap()).collect();
        assert!(primes.iter().all(|&p| p > 2 && p < 1 << 44));
        factors.push(primes);
    }
    assert_eq!(factors.len(), 24);
    let mut spans = vec![1; factors.len()];
    let dependencies = fs::read_to_string(&args[2]).unwrap();
    let mut lines = dependencies.lines();
    let header: Vec<_> = lines.next().unwrap().split('\t').collect();
    let col = |key: &str| header.iter().position(|&s| s == key).unwrap();
    let (idx, dep, active, x, y) = (col("idx"), col("dep"), col("active"), col("x"), col("y"));
    println!("idx\tdep\tprojective_signs\tspan_bits\trank\tblocks");
    for line in lines {
        let fields: Vec<_> = line.split('\t').collect();
        let i: usize = fields[idx].parse().unwrap();
        let primes = &factors[i];
        let mut row = 0;
        if fields[active].parse::<usize>().unwrap() > 0 {
            for (j, &p) in primes.iter().enumerate() {
                let a = residue(fields[x], p);
                let b = residue(fields[y], p);
                assert!(b != 0 && (a == b || a == p-b), "not a unit square congruence");
                if a != b { row |= 1 << j; }
            }
            if row & 1 != 0 { row ^= (1 << primes.len())-1; }
        }
        spans[i] = extend(spans[i], row);
        let s = spans[i];
        println!("{}\t{}\t{}\t{}\t{}\t{}",i,fields[dep],row,s,s.count_ones().ilog2(),classes(primes.len(),s));
    }
}
