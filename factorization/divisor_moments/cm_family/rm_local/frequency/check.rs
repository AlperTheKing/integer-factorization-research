#[allow(dead_code)]
mod local {
    include!("../check.rs");

    pub fn good(p: i64, s: i64, t: i64) -> Option<(i64, i64)> {
        let red = |x: i64| x.rem_euclid(p);
        let den = red(s * s - 2);
        let inv = (1..p).find(|&i| red(i * den) == 1)?;
        let v = red((s * s + 2) * inv);
        let vv = red(v * v);
        let c = red(vv * t - 1);
        let v4 = red(vv * vv);
        [
            2 * v,
            vv - 1,
            vv + 1,
            c,
            t * t - 4 * c,
            v4 - t * vv + c,
            1 - t * vv + c * v4,
        ]
        .iter()
        .all(|&a| red(a) != 0)
        .then_some((v, c))
    }
    pub fn counts(p: i64, s: i64, t: i64) -> (i64, i64, i64) {
        let (v, c) = good(p, s, t).unwrap();
        let field = Field::new(p);
        let mut squares = vec![0u8; (p * p) as usize];
        for a in 0..p {
            for b in 0..p {
                let (c, d) = field.mul((a, b), (a, b));
                squares[(c * p + d) as usize] += 1;
            }
        }
        let value = |x: Elem| {
            let xx = field.mul(x, x);
            let quartic = field.add(field.add(field.mul(xx, xx), field.scale(-t, xx)), (c, 0));
            let lin = field.mul(field.add(field.scale(v, x), (-1, 0)), field.add(x, (-v, 0)));
            field.mul(lin, quartic)
        };
        let c1 = field.roots[v as usize]
            + (0..p)
                .map(|u| {
                    let scalar = field.red(
                        field.red((v * u - 1) * (u - v)) * field.red(u.pow(4) - t * u * u + c),
                    );
                    assert_eq!(value((u, 0)), (scalar, 0));
                    field.roots[scalar as usize]
                })
                .sum::<i64>();
        let mut c2 = 2;
        for a in 0..p {
            for b in 0..p {
                let (u, v) = value((a, b));
                let roots = squares[(u * p + v) as usize] as i64;
                assert_eq!(
                    roots,
                    field.roots[field.red(u * u - field.nonsquare * v * v) as usize]
                );
                c2 += roots;
            }
        }
        assert_eq!((c1 * c1 + c2) % 2, 0);
        let h = (c1 * c1 + c2) / 2 - p;
        // Both Hasse-Weil inequalities; integral form avoids square roots.
        assert!((c1 - p - 1).pow(2) <= 16 * p && (c2 - p * p - 1).abs() <= 4 * p);
        (c1, c2, h)
    }
}
fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn prime(n: u64) -> bool {
    n >= 2 && (2..=n.isqrt()).all(|d| n % d != 0)
}
fn random(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e3779b97f4a7c15);
    let mut x = *state;
    x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
    x ^ (x >> 31)
}
fn uniform(state: &mut u64, n: u64) -> u64 {
    let cutoff = n.wrapping_neg() % n;
    loop {
        let x = random(state);
        if x >= cutoff {
            return x % n;
        }
    }
}
fn params(state: &mut u64, p: i64) -> (i64, i64) {
    loop {
        let s = uniform(state, p as u64) as i64;
        let t = uniform(state, p as u64) as i64;
        if local::good(p, s, t).is_some() {
            return (s, t);
        }
    }
}
fn valuation(mut n: u128, r: u128) -> u32 {
    let mut exponent = 0;
    while n % r == 0 {
        n /= r;
        exponent += 1;
    }
    exponent
}
fn main() {
    let primes: Vec<i64> = (101..=509).filter(|&p| prime(p as u64)).collect();
    let m = (1..=47u128).fold(1, |v, k| v / gcd(v, k) * k);
    assert_eq!(local::counts(257, 6, 21), (282, 66114, 72562));
    assert_eq!(local::counts(487, 25, 99), (492, 235746, 238418));
    println!("panel\trow\tp\ts_p\tt_p\tC1p\tC2p\tHp\tTp\tq\ts_q\tt_q\tC1q\tC2q\tHq\tTq\tg\tclass\tpermits_5183");
    for (panel, mut state) in [
        ("primary", 0xab87d9032fc646a1),
        ("confirmation", 0x52f0495c6a341bd7),
    ] {
        let mut totals = [0usize; 6];
        let mut draws = Vec::new();
        // Generate all samples from the seeded distribution before any order-dependent step.
        for _ in 0..128 {
            let p = primes[uniform(&mut state, primes.len() as u64) as usize];
            let mut q = p;
            while q == p {
                q = primes[uniform(&mut state, primes.len() as u64) as usize];
            }
            draws.push((p, params(&mut state, p), q, params(&mut state, q)));
        }
        for (i, (p, (s, t), q, (u, v))) in draws.into_iter().enumerate() {
            let (a, b, h) = local::counts(p, s, t);
            let (x, y, j) = local::counts(q, u, v);
            let tp = h as u128 / gcd(h as u128, m);
            let tq = j as u128 / gcd(j as u128, m);
            let g = gcd(tp, tq);
            let class = if g == 1 {
                "trivial"
            } else if prime(g as u64) && tp % (g * g) != 0 && tq % (g * g) != 0 {
                "prime_cyclic"
            } else {
                "open"
            };
            totals[match class {
                "trivial" => 0,
                "prime_cyclic" => 1,
                _ => 2,
            }] += 1;
            let rank_cap =
                |group_order: u128, r: u128| valuation(group_order, r) / (valuation(m, r) + 1);
            if class == "open"
                && !(prime(g as u64) && rank_cap(h as u128, g) <= 1 && rank_cap(j as u128, g) <= 1)
            {
                totals[3] += 1;
            }
            totals[4] += usize::from(g % 5183 == 0);
            totals[5] += usize::from(tp % 5183 == 0) + usize::from(tq % 5183 == 0);
            println!("{panel}\t{i}\t{p}\t{s}\t{t}\t{a}\t{b}\t{h}\t{tp}\t{q}\t{u}\t{v}\t{x}\t{y}\t{j}\t{tq}\t{g}\t{class}\t{}",usize::from(g%5183==0));
        }
        eprintln!("{panel}: trivial={}, simple_prime={}, initially_open={}, open_after_rank_ceiling={}, 5183_pair_eligible={}, 5183_single_eligible={}",totals[0],totals[1],totals[2],totals[3],totals[4],totals[5]);
    }
}
