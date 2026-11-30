// Exhaustive parity-dependency and signed-gcd certificate for two small inputs.
use std::collections::{BTreeMap, BTreeSet};

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn inverse(a: u64, n: u64) -> u64 {
    let (mut r, mut s) = (i128::from(n), i128::from(a));
    let (mut u, mut v) = (0i128, 1i128);
    while s != 0 {
        let k = r / s;
        (r, s) = (s, r - k * s);
        (u, v) = (v, u - k * v);
    }
    assert_eq!(r, 1);
    u.rem_euclid(i128::from(n)) as u64
}

fn power(mut a: u64, mut k: u64, n: u64) -> u64 {
    let mut y = 1;
    while k != 0 {
        if k & 1 != 0 {
            y = y * a % n;
        }
        a = a * a % n;
        k >>= 1;
    }
    y
}

fn factor(mut n: u64) -> BTreeMap<u64, u32> {
    let mut f = BTreeMap::new();
    let mut d = 2;
    while d * d <= n {
        while n % d == 0 {
            *f.entry(d).or_insert(0) += 1;
            n /= d;
        }
        d = if d == 2 { 3 } else { d + 2 };
    }
    if n > 1 {
        f.insert(n, 1);
    }
    f
}

struct Row {
    x: u64,
    factors: BTreeMap<u64, u32>,
}

fn divisors(n: u64, x: u64, y: u64) -> (u64, u64) {
    (gcd(x.abs_diff(y), n), gcd(x + y, n))
}

fn dependencies(n: u64, m: u64, rows: &[Row]) -> Vec<(u64, u64)> {
    let mut productive = Vec::new();
    let mut closed = 0;
    for mask in 1..(1u64 << rows.len()) {
        let mut x = 1;
        let mut es = BTreeMap::new();
        for (i, row) in rows.iter().enumerate() {
            if mask & (1u64 << i) == 0 {
                continue;
            }
            x = x * power(row.x, m, n) % n;
            for (&p, &e) in &row.factors {
                *es.entry(power(p, m, n)).or_insert(0u32) += e;
            }
        }
        if es.values().any(|e| e % 2 != 0) {
            continue;
        }
        closed += 1;
        let y = es
            .into_iter()
            .fold(1, |v, (label, e)| v * power(label, u64::from(e / 2), n) % n);
        assert_eq!(x * x % n, y * y % n);
        let (minus, plus) = divisors(n, x, y);
        println!("dependency M={m} mask={mask} X={x} Y={y} gcd_minus={minus} gcd_plus={plus}");
        if 1 < minus && minus < n {
            productive.push((mask, minus));
        }
        assert_eq!(1 < minus && minus < n, 1 < plus && plus < n);
    }
    println!(
        "summary M={m} subsets={} parity_closed={closed} productive={}",
        (1u64 << rows.len()) - 1,
        productive.len()
    );
    productive
}

fn control(n: u64, name: &str, bases: &BTreeSet<u64>, e: u64) {
    let numbers = std::iter::once(1)
        .chain(bases.iter().copied().filter(|&b| b != 1))
        .map(|a| (a, power(a, e, n)))
        .collect::<Vec<_>>();
    let mut hits = 0;
    let mut first = String::new();
    for (i, &(a, x)) in numbers.iter().enumerate() {
        for &(b, y) in &numbers[i + 1..] {
            let (subtract, add) = divisors(n, x, y);
            for (sign, g) in [("-", subtract), ("+", add)] {
                if 1 < g && g < n {
                    if hits == 0 {
                        first = format!(" first=gcd({a}^{e}{sign}{b}^{e},N)={g}");
                    }
                    hits += 1;
                }
            }
        }
    }
    let tests = numbers.len() * (numbers.len() - 1);
    println!("control {name} e={e} signed_gcds={tests} proper={hits}{first}");
}

fn unit_control(n: u64, bases: &BTreeSet<u64>, e: u64) {
    let hit = bases.iter().find_map(|&a| {
        let (minus, plus) = divisors(n, power(a, e, n), 1);
        [("-", minus), ("+", plus)]
            .into_iter()
            .find(|&(_, g)| 1 < g && g < n)
            .map(|(sign, g)| format!("gcd({a}^{e}{sign}1,N)={g}"))
    });
    println!(
        "unit_control e={e} first={}",
        hit.as_deref().unwrap_or("none")
    );
}

fn extra_controls(n: u64, m: u64, raw: &BTreeSet<u64>, depth2: u32) {
    let bases: Vec<_> = std::iter::once(1).chain(raw.iter().copied()).collect();
    let mut same_hits = 0;
    let exps: BTreeSet<_> = (1..=m)
        .flat_map(|d| (0..=depth2).map(move |j| d << j))
        .collect();
    for e in &exps {
        let ys: Vec<_> = bases.iter().map(|&a| power(a, *e, n)).collect();
        for (i, &x) in ys.iter().enumerate() {
            for &y in &ys[i + 1..] {
                let (lo, hi) = divisors(n, x, y);
                same_hits += [lo, hi].into_iter().filter(|&g| g > 1 && g < n).count();
            }
        }
    }
    println!(
        "equal_power_control all d<=M and all two-parts tested_exponents={} proper={same_hits}",
        exps.len()
    );
    for (name, es) in [
        ("one_and_M", vec![1, m]),
        ("two_parts", vec![1, 2, m, 2 * m]),
        ("through_M", (1..=m).collect()),
    ] {
        let mut previous = Vec::new();
        let mut first = None;
        for e in es {
            for &a in &bases {
                let x = power(a, e, n);
                for &(older, b, y) in &previous {
                    if older == e {
                        continue;
                    }
                    let (lo, hi) = divisors(n, x, y);
                    for (sgn, g) in [("-", lo), ("+", hi)] {
                        if g > 1 && g < n && first.is_none() {
                            first = Some(format!("gcd({a}^{e}{sgn}{b}^{older},N)={g}"));
                        }
                    }
                }
                previous.push((e, a, x));
            }
        }
        println!(
            "unequal_power_control {name} first={}",
            first.as_deref().unwrap_or("none")
        );
    }
    let mut multiple = 1;
    for b in 2..=m {
        multiple = multiple / gcd(multiple, b) * b;
        let g = gcd(power(2, multiple, n).abs_diff(1), n);
        if g > 1 && g < n {
            println!("pminus1 base=2 first_B={b} gcd={g}");
            break;
        }
    }
}

fn audit(n: u64, m: u64, depth: u32, expected_mask: u64, expected_factor: u64) {
    assert!(n < u64::from(u32::MAX) && m % 2 == 1);
    let mut rows = Vec::new();
    let mut labels = BTreeSet::new();
    let mut roots = BTreeSet::new();
    let mut square_parts = Vec::new();
    println!("N={n} M={m} depth={depth}");
    for i in 1..=depth {
        let x = n.isqrt() + u64::from(i);
        let v = x * x - n;
        let f = factor(v);
        assert_eq!(f.iter().map(|(&p, &e)| p.pow(e)).product::<u64>(), v);
        let d = gcd(x, n);
        let d2 = gcd(v, n);
        assert_eq!((d, d2), (1, 1));
        println!(
            "row {i} x={x} rhs={v} factors={f:?} gcd_x={d} gcd_rhs={d2} rhs_square={}",
            v.isqrt().pow(2) == v
        );
        labels.extend(f.keys().copied());
        roots.insert(x);
        square_parts.push(f.iter().map(|(&p, &e)| p.pow(e / 2)).product::<u64>());
        rows.push(Row { x, factors: f });
    }
    let mut classes = BTreeMap::new();
    for &p in &labels {
        classes
            .entry(power(p, m, n))
            .or_insert_with(Vec::new)
            .push(p);
    }
    for (value, members) in classes.into_iter().filter(|(_, ps)| ps.len() > 1) {
        println!("merged {members:?} residue={value}");
    }
    assert!(dependencies(n, 1, &rows).is_empty());
    let found = dependencies(n, m, &rows);
    assert_eq!(found, vec![(expected_mask, expected_factor)]);
    let p = found[0].1;
    let q = n / p;
    assert!(
        p * q == n
            && p != q
            && factor(p) == BTreeMap::from([(p, 1)])
            && factor(q) == BTreeMap::from([(q, 1)])
    );
    println!("factor_pair {p} {q}");
    let raw = labels.union(&roots).copied().collect::<BTreeSet<_>>();
    let normalized = rows
        .iter()
        .zip(square_parts)
        .map(|(row, s)| {
            let inv = inverse(s, n);
            assert_eq!(s * inv % n, 1);
            row.x * inv % n
        })
        .collect::<BTreeSet<_>>();
    let all = raw.union(&normalized).copied().collect::<BTreeSet<_>>();
    let depth2 = (p - 1).trailing_zeros().max((q - 1).trailing_zeros());
    let exps = (0..=depth2)
        .flat_map(|j| [1u64 << j, m << j])
        .collect::<BTreeSet<_>>();
    for e in exps {
        unit_control(n, &raw, e);
        for (label, set) in [
            ("labels", &labels),
            ("x", &roots),
            ("raw_union", &raw),
            ("normalized_x", &normalized),
            ("raw_and_normalized", &all),
        ] {
            control(n, label, set, e);
        }
    }
    extra_controls(n, m, &raw, depth2);
    let fermat = (p + q) / 2;
    assert_eq!(fermat * fermat - n, (p.abs_diff(q) / 2).pow(2));
    println!("fermat_x={fermat} position={}", fermat - n.isqrt());
}

fn main() {
    audit(647866397, 31, 6, 48, 9239);
    audit(1978237, 13, 6, 58, 521);
}
