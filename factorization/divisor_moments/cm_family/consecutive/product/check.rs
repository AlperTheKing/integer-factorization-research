fn check_list(n: u64, input: &[u64]) {
    let m = Montgomery::new(n);
    let mut xs = input.to_vec();
    xs.sort_unstable();
    xs.dedup();
    let oracle = (0..xs.len()).any(|i| {
        xs[..i].iter().any(|&x| {
            let g = gcd(n, xs[i] - x);
            g > 1 && g < n
        })
    });
    for f in [direct(m, &xs), derivative(m, &xs)] {
        assert_eq!(f.is_some(), oracle, "n={n}, data={xs:?}");
        if let Some(d) = f {
            assert!(d > 1 && d < n && n % d == 0);
        }
    }
    if !xs.is_empty() {
        let d = values(n, &xs);
        for (i, &x) in xs.iter().enumerate() {
            let mut expected = 1;
            for (j, &y) in xs.iter().enumerate() {
                if j != i {
                    expected = ref_mul(expected, (n + x - y) % n, n);
                }
            }
            assert_eq!(expected, d[i], "F' mismatch modulo {n}");
        }
    }
}
fn check_product() {
    let mut count = 0;
    for n in [15, 21, 25, 35, 45, 49, 63, 77] {
        for xs in [
            vec![],
            vec![1],
            vec![2, 2, 2],
            vec![0, 1, 2],
            vec![0, 3, 5, 0, 3, 5],
        ] {
            check_list(n, &xs);
            count += 1;
        }
        for a in 0..n {
            for b in 0..n {
                for c in [0, 1, 2, 3, 4, 5, 6, 7, 8, 9] {
                    check_list(n, &[a, b, c]);
                    count += 1;
                }
            }
        }
    }
    // At 0 the differences to 5 and 7 kill its derivative modulo all 35.
    // 5 and 7 are different partners; a whole-modulus duplicate is also present.
    check_list(35, &[0, 0, 5, 7]);
    assert_eq!(values(35, &[0, 5, 7])[0], 0);
    let m = Montgomery::new(35);
    let lift = |d: u64, z: u64| (m.encode(ref_mul(d, z, 35)), m.encode(z));
    let a = affine(m, vec![lift(6, 2), lift(1, 1), lift(6, 3), (m.one, 0)]).unwrap();
    assert_eq!(a, vec![1, 6]);
    assert_eq!(affine(m, vec![lift(2, 5), lift(3, 2)]).unwrap_err(), 5);
    assert!([5, 7].contains(&affine(m, vec![lift(2, 5), lift(3, 7)]).unwrap_err()));
    let mut state = 0x3391450267a031d5;
    for n in [
        1009 * 1013,
        37561 * 83903,
        1_073_741_789 * 1_073_741_783,
        17u64.pow(12),
    ] {
        let m = Montgomery::new(n);
        for size in [48, 256, 1024] {
            let mut xs = Vec::new();
            let mut coords = Vec::new();
            for _ in 0..size {
                let x = draw_residue(&mut state, n);
                let mut z = draw_residue(&mut state, n);
                while gcd(n, z) != 1 {
                    z = draw_residue(&mut state, n);
                }
                xs.push(x);
                coords.push((m.encode(ref_mul(x, z, n)), m.encode(z)));
            }
            xs.sort_unstable();
            xs.dedup();
            let got = affine(m, coords).unwrap();
            assert_eq!(xs, got);
            check_list(n, &xs);
            count += 1;
        }
    }
    println!("{count} finite lists, all direct and derivative decisions and all FLINT derivative values agreed with independent word arithmetic");
    println!("Partial denominator gcd, mixed saturation, global infinity and duplicate normalization checks passed");
}
