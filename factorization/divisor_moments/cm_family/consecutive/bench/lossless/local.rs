fn validate_shape<const K: usize>(mask: &[u64; K]) {
    for (index, &row) in mask.iter().enumerate() {
        assert_eq!(row >> index, 0);
    }
    println!(
        "safe K={K} pairs={} bytes={}",
        mask.iter().map(|r| r.count_ones()).sum::<u32>(),
        std::mem::size_of_val(mask)
    );
}
fn local_keys(n: u64, idx: usize, p: u64) -> Vec<Option<u64>> {
    let m = Montgomery::new(n);
    let mut state = seed(n, idx);
    let (x, y) = loop {
        let (q, _, b) = sample::<true>(m, &mut state);
        let g = gcd(b, n);
        if g == n {
            continue;
        }
        assert_eq!(g, 1, "sample yielded a discriminant factor");
        break (m.mul(q.x, 1) % p, m.mul(q.y, 1) % p);
    };
    let mut q = Some((x, y));
    for e in B1_POWERS {
        q = affine_times(p, q, e);
    }
    let mut current = None;
    (0..48)
        .map(|_| {
            current = affine_plus(p, current, q);
            current.map(|pt| powmod(pt.0, 3, p))
        })
        .collect()
}
fn separating<const K: usize>(pp: &[Option<u64>], qq: &[Option<u64>], mask: &[u64; K]) -> u8 {
    let mut result = 0;
    for a in 0..K {
        for b in 0..a {
            if mask[a] >> b & 1 == 0 {
                continue;
            }
            match (pp[a] == pp[b], qq[a] == qq[b]) {
                (true, false) => result |= 1,
                (false, true) => result |= 2,
                _ => (),
            }
        }
    }
    result
}
fn local_report(path: &str) {
    let mut categories = [[0usize; 16]; 2];
    let text = fs::read_to_string(path).unwrap();
    for row in text.lines().skip(1) {
        let vals: Vec<u64> = row.split('\t').map(|x| x.parse().unwrap()).collect();
        let (n, p, q) = (vals[1], vals[2], vals[3]);
        assert!(prime(p) && prime(q) && p * q == n);
        for k in 0..4 {
            let pp = local_keys(n, k, p);
            let qq = local_keys(n, k, q);
            let cases = [
                (separating(&pp, &qq, &FULL24), separating(&pp, &qq, &MASK24)),
                (separating(&pp, &qq, &FULL48), separating(&pp, &qq, &MASK48)),
            ];
            for (size, (full, safe)) in cases.into_iter().enumerate() {
                assert_eq!(full == 0, safe == 0, "n={n}, curve={k}, width_index={size}");
                assert_eq!(safe & !full, 0);
                categories[size][(full * 4 + safe) as usize] += 1;
            }
        }
    }
    println!("K\tfull_sides\tsafe_sides\tcurve_positions");
    for (k, row) in [24, 48].into_iter().zip(categories) {
        assert_eq!(row.iter().sum::<usize>(), 576);
        for (j, count) in row.into_iter().enumerate() {
            if count > 0 {
                println!("{}\t{}\t{}\t{}", k, j / 4, j % 4, count);
            }
        }
    }
}
