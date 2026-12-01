#[allow(dead_code)]
mod twist;
use std::collections::BTreeMap;

fn value((x, y): twist::Point, p: u64) -> u64 {
    assert!(x != 0 || y != 0);
    if y == 0 {
        return p;
    }
    let inv = (1..p).find(|&t| (t * y) % p == 1).unwrap();
    x * inv % p
}

fn main() {
    let mut maps = [0usize; 2];
    let mut fibers = [0usize; 2];
    let mut points = [0usize; 2];
    for p in (5u64..=199).filter(|&p| (2..=p.isqrt()).all(|d| p % d != 0)) {
        for a in 0..=32.min(p - 1) {
            let h = (a * a + 1) % p;
            if h == 0 {
                continue;
            }
            let split = usize::from((1..p).any(|r| (r * r + h) % p == 0));
            let mut counts = BTreeMap::new();
            for t in 0..=p {
                let (x, y) = if t == p { (1, 0) } else { (t, 1) };
                let (b, c) = twist::squared_coordinates((x, y), a, p);
                let d = (p - (b + c) % p) % p;
                assert_eq!((d + h * ((x * x + y * y) % p).pow(2)) % p, 0);
                let (f, g) = twist::twist_map((x, y), a, p);
                let regular = f != 0 && g != 0 && b != c && c != d && d != b;
                let group = counts.entry(value((f, g), p)).or_insert((regular, 0));
                assert_eq!(group.0, regular);
                group.1 += 1;
            }
            maps[split] += 1;
            for (regular, size) in counts.values() {
                if *regular {
                    assert_eq!(*size, [8, 24][split]);
                    fibers[split] += 1;
                    points[split] += size;
                }
            }
        }
    }
    assert!(fibers.iter().all(|&n| n > 0));
    println!("character\tcharts\tregular_fibers\tregular_preimages\tfiber_size");
    for i in 0..2 {
        println!(
            "{}\t{}\t{}\t{}\t{}",
            [-1, 1][i],
            maps[i],
            fibers[i],
            points[i],
            [8, 24][i]
        );
    }
}
