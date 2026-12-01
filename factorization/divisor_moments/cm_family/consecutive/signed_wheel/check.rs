use std::{collections::BTreeSet, env, fs};

type Column = (usize, usize);
fn col(left: usize, right: usize) -> Column {
    assert!(left < right && left % 2 == 1 && right % 2 == 1);
    ((right + left) / 2, (right - left) / 2)
}
fn hit((a, b): Column, h: usize) -> bool {
    a.abs_diff(b) % h == 0 || (a + b) % h == 0
}
fn prime(n: usize) -> bool {
    n >= 2 && (2..=n.isqrt()).all(|k| n % k != 0)
}
fn paired(targets: &[usize]) -> Vec<Column> {
    targets
        .chunks(2)
        .map(|c| match c {
            [p, q] => col(*p, *q),
            [p] => col(1, *p),
            _ => unreachable!(),
        })
        .collect()
}
fn fixed(targets: &[usize]) -> Vec<Column> {
    let mut v = Vec::new();
    for c in targets.chunks(3) {
        match c {
            [p, q, r] => v.extend([col(*p, *q), col(*q, *r)]),
            _ => v.extend(c.iter().map(|&p| col(1, p))),
        }
    }
    v
}
fn signature(cols: &[Column], h: usize) -> Vec<usize> {
    cols.iter()
        .enumerate()
        .filter_map(|(i, &c)| hit(c, h).then_some(i))
        .collect()
}
fn check_model(targets: &[usize], upper: usize) -> usize {
    let a = paired(targets);
    let b = fixed(targets);
    assert_eq!(a.len(), targets.len().div_ceil(2));
    assert_eq!(b.len(), (2 * targets.len()).div_ceil(3));
    let mut codes = BTreeSet::new();
    let mut buckets = vec![Vec::new(); a.len()];
    for h in 2..=upper + 3 {
        let want = targets.contains(&h);
        let prof = signature(&b, h);
        let id = signature(&a, h);
        assert_eq!(!prof.is_empty(), want);
        assert_eq!(id.len(), usize::from(want));
        if want {
            assert!(codes.insert(prof));
            buckets[id[0]].push(h);
        }
    }
    for (i, members) in buckets.iter().enumerate() {
        let (x, y) = a[i];
        if let [p, q] = members[..] {
            assert!(y % p != 0 && y % q != 0);
            assert!(hit((x + 1, y + 1), p) && !hit((x + 1, y + 1), q));
            let shifted = if y > 1 { (x - 1, y - 1) } else { (x - 2, 1) };
            assert!(shifted.0 + shifted.1 <= upper && hit(shifted, p) && !hit(shifted, q));
        } else {
            assert_eq!(members.len(), 1);
        }
    }
    // Different occupied buckets are separated by a primary column.
    // Check every pair of occupied classes explicitly, plus the all-zero class.
    let classes = std::iter::once(upper + 3)
        .chain(targets.iter().copied())
        .collect::<Vec<_>>();
    let primary = classes
        .iter()
        .map(|&h| signature(&a, h))
        .collect::<Vec<_>>();
    let mut pairs = 0;
    for i in 0..classes.len() {
        for j in 0..i {
            if primary[i] == primary[j] {
                let (x, y) = a[primary[i][0]];
                assert_ne!(
                    hit((x + 1, y + 1), classes[i]),
                    hit((x + 1, y + 1), classes[j])
                );
            }
            pairs += 1;
        }
    }
    pairs
}
fn indices(c: &[Column]) -> BTreeSet<usize> {
    c.iter().flat_map(|&(a, b)| [a, b]).collect()
}
fn native_level(header: &str, b1: usize) -> (Vec<Column>, usize) {
    let name = format!("static const uint8_t edw2_s2_{b1}[");
    let tail = header.split_once(&name).unwrap().1;
    let body = tail.split_once('{').unwrap().1.split_once('}').unwrap().0;
    let mut cols = Vec::new();
    let mut a = 30;
    let mut moves = 0;
    for b in body
        .split(',')
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(|s| s.parse::<usize>().unwrap())
    {
        if b == 0 {
            a += 120;
            moves += 1;
        } else {
            cols.push((a, b));
        }
    }
    (cols, moves)
}

// Enumerate two local groups independently, keeping infinity as (1:0) for the comparison.
type Point = Option<(i64, i64)>;
fn add(p: i64, b: Point, c: Point) -> Point {
    let (Some((x, y)), Some((u, v))) = (b, c) else {
        return b.or(c);
    };
    if x == u && (y + v) % p == 0 {
        return None;
    }
    let (n, d) = if x == u {
        (3 * x * x + 1, 2 * y)
    } else {
        (v - y, u - x)
    };
    let inv = (1..p).find(|k| (d * k).rem_euclid(p) == 1).unwrap();
    let m = (n * inv).rem_euclid(p);
    let x3 = (m * m - x - u).rem_euclid(p);
    Some((x3, (m * (x - x3) - y).rem_euclid(p)))
}
fn points(p: i64, h: usize) -> (i64, (i64, i64), Vec<Point>) {
    for b in 0..p {
        if (4 + 27 * b * b) % p == 0 {
            continue;
        }
        for x in 0..p {
            for y in 0..p {
                if (x * x * x + x + b - y * y).rem_euclid(p) != 0 {
                    continue;
                }
                let q = Some((x, y));
                let mut v = vec![None, q];
                while v.len() <= h && v.last().unwrap().is_some() {
                    v.push(add(p, *v.last().unwrap(), q));
                }
                if v.len() == h + 1 && v[h].is_none() {
                    return (b, (x, y), v);
                }
            }
        }
    }
    panic!("missing order in field")
}
fn abscissa(point: Point) -> (i64, i64) {
    point.map_or((1, 0), |(x, _)| (x, 1))
}
fn witness() {
    let (b, p1, v) = points(11, 5);
    let (c, p2, w) = points(13, 7);
    let cross = |t: &[Point], h: usize, a: usize, b: usize| {
        let (x, z) = abscissa(t[a % h]);
        let (y, w) = abscissa(t[b % h]);
        x * w - y * z
    };
    let mut residues = Vec::new();
    for (a, k) in [col(5, 7), (7, 2)] {
        let u = cross(&v, 5, a, k).rem_euclid(11);
        let z = cross(&w, 7, a, k).rem_euclid(13);
        let r = (0..143).find(|t| t % 11 == u && t % 13 == z).unwrap();
        residues.push(r);
    }
    assert_eq!(residues[0], 0);
    assert!(residues[1] % 11 == 0 && residues[1] % 13 != 0);
    println!("CRT witness fields 11 and 13, E:y²=x³+x+B, B={b}/{c}, Q={p1:?}/{p2:?}; locally normalized cross-residues modulo 143 are {residues:?}");
}
fn main() {
    let src = fs::read_to_string(env::args().nth(1).expect("edw_tiny_v2.h")).unwrap();
    let (reference, moves) = native_level(&src, 47);
    let b2 = 1175;
    let targets = (48..=b2).filter(|&i| prime(i)).collect::<Vec<_>>();
    assert!(targets.iter().all(|&p| p * p > b2));
    let checked = check_model(&targets, b2);
    for m in 0..=11 {
        check_model(&targets[..m], b2);
    }
    let non_native = targets
        .iter()
        .filter(|&&q| !reference.iter().any(|&c| hit(c, q)))
        .count();
    println!("target prime orders {} noncovered by native {} checked unordered distinct order classes {}",targets.len(),non_native,checked);
    println!("schedule\tcomparisons\tcompared_indices\tlower_bound_index_ops\tmax_index\tconsecutive_chain_ops\tnon_target_positive_orders");
    for (n, v) in [
        ("native", reference),
        ("adaptive_primary", paired(&targets)),
        ("fixed", fixed(&targets)),
    ] {
        let ids = indices(&v);
        let limit = v.iter().map(|&(a, b)| a + b).max().unwrap().max(b2 + 2);
        let extra = (2..=limit)
            .filter(|h| !targets.contains(h) && v.iter().any(|&c| hit(c, *h)))
            .count();
        println!(
            "{n}\t{}\t{}\t{}\t{}\t{}\t{}",
            v.len(),
            ids.len(),
            ids.len() - usize::from(ids.contains(&1)),
            ids.last().unwrap(),
            ids.last().unwrap() - 1,
            extra
        );
    }
    println!(
        "native group operations in specified differential chains = 27 + {moves} = {}",
        27 + moves
    );
    witness();
}
