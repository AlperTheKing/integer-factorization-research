#[allow(dead_code)]
mod study {
    include!("check.rs");
    use std::collections::BTreeMap;

    fn signed_mask(cols: &[Column], h: usize) -> Vec<(usize, bool)> {
        cols.iter()
            .enumerate()
            .filter(|(_, &c)| hit(c, h))
            .map(|(i, &(a, b))| (i, hit((a + 1, b + 1), h)))
            .collect()
    }
    fn audit(b1: usize, b2: usize, cols: &[Column]) {
        let limit = cols.iter().map(|&(a, b)| a + b).max().unwrap();
        let targets: Vec<usize> = (b1 + 1..=b2).filter(|&i| prime(i)).collect();
        let max_per_endpoint = cols
            .iter()
            .flat_map(|&(a, b)| [a + b, a.abs_diff(b)])
            .map(|e| {
                assert!(e > 0);
                targets.iter().filter(|&&p| e % p == 0).count()
            })
            .max()
            .unwrap();
        assert_eq!(max_per_endpoint, 1);
        let mut binary: BTreeMap<Vec<usize>, Vec<usize>> = BTreeMap::new();
        let mut oriented = BTreeSet::new();
        for &q in &targets {
            assert!(cols.iter().any(|&(a, b)| a.abs_diff(b) == q || a + b == q));
            let v = signature(cols, q);
            assert!(!v.is_empty());
            binary.entry(v).or_default().push(q);
            assert!(oriented.insert(signed_mask(cols, q)));
        }
        let mut equal_pairs = 0;
        let mut jointly_hit = 0;
        let mut first_example = None;
        for (profile, group) in &binary {
            for (i, &p) in group.iter().enumerate() {
                for &q in &group[..i] {
                    equal_pairs += 1;
                    for &j in profile {
                        let (a, b) = cols[j];
                        assert_ne!(a.abs_diff(b) % p == 0, a.abs_diff(b) % q == 0);
                        assert_ne!(hit((a + 1, b + 1), p), hit((a + 1, b + 1), q));
                        jointly_hit += 1;
                        first_example.get_or_insert((q, p, a, b));
                    }
                }
            }
        }
        let mut mixed_after = 0;
        let mut mixed_before = 0;
        let mut mixed_nonseparating_columns = 0;
        for h in (2..=limit).filter(|h| targets.binary_search(h).is_err()) {
            if let Some(bucket) = binary.get(&signature(cols, h)) {
                mixed_before += bucket.len();
                let hsign = signed_mask(cols, h);
                for &q in bucket {
                    let qsign = signed_mask(cols, q);
                    mixed_nonseparating_columns +=
                        qsign.iter().zip(&hsign).filter(|(p, s)| p == s).count();
                }
                mixed_after += bucket
                    .iter()
                    .filter(|&&q| signed_mask(cols, q) == hsign)
                    .count();
            }
        }
        assert_eq!(mixed_after, 0);
        assert_eq!(targets.len() - binary.len(), equal_pairs); // All non-singleton buckets have exactly two members.
        println!("{b1}\t{b2}\t{limit}\t{}\t{}\t{}\t{}\t{}\t{}\t{equal_pairs}\t{jointly_hit}\t{mixed_before}\t{mixed_after}\t{mixed_nonseparating_columns}\t{first_example:?}",
                 cols.len(), targets.len(), max_per_endpoint, binary.len()+1, oriented.len()+1, targets.len()-equal_pairs*2);
    }
    fn identical_profile_example(cols: &[Column]) {
        let (p, q) = (107i64, 149i64);
        let (h, k) = (127usize, 173usize);
        let (b1, w1, one) = points(p, h);
        let (b2, w2, two) = points(q, k);
        let (a, b) = (150, 23);
        let loc = |v: &[Point], h, a: usize, b: usize| {
            let (x, z) = abscissa(v[a % h]);
            let (y, w) = abscissa(v[b % h]);
            x * w - y * z
        };
        let crt = |u: i64, v: i64| {
            (0..p * q)
                .find(|x| x % p == u.rem_euclid(p) && x % q == v.rem_euclid(q))
                .unwrap()
        };
        let mut joins = Vec::new();
        for &(i, j) in cols {
            let u = loc(&one, h, i, j);
            let v = loc(&two, k, i, j);
            assert_eq!(u % p == 0, v % q == 0);
            if u % p == 0 {
                joins.push((i, j));
            }
        }
        assert_eq!(joins, vec![(a, b)]);
        let shifted = crt(loc(&one, h, a + 1, b + 1), loc(&two, k, a + 1, b + 1));
        assert!(shifted % p == 0 && shifted % q != 0);
        eprintln!("Constructed sign-essential case N={}, local fields {p}/{q}, E:y²=x³+x+B, B={b1}/{b2}, Q={w1:?}/{w2:?}, orders {h}/{k}; jointly-hit B1=47 columns {joins:?}, shifted cross residue {shifted}, gcd {p}.",p*q);
    }
    pub(super) fn run() {
        let header = fs::read_to_string(env::args().nth(1).unwrap()).unwrap();
        let meta = header
            .split_once("static const edw2_level_t edw2_levels[EDW2_NLEVELS] = {")
            .unwrap()
            .1
            .split_once("};")
            .unwrap()
            .0;
        println!("B1\tB2\tmax_sum\tnative_cols\ttargets\tmax_distinct_targets_per_endpoint\tbinary_profiles_with_empty\toriented_profiles_with_empty\tunique_targets_before\tindistinguishable_target_pairs\torientations_checked\tmixed_pairs_equal_before\tmixed_pairs_equal_after\tmixed_nonseparating_columns\tfirst_example(q,q2,A,b)");
        let mut levels = 0;
        for level in meta.lines().filter(|l| l.contains("edw2_chain_")) {
            let mut fields = level.trim().trim_start_matches('{').split(',');
            let b1 = fields.next().unwrap().trim().parse().unwrap();
            let b2 = fields.next().unwrap().trim().parse().unwrap();
            let cols = native_level(&header, b1).0;
            audit(b1, b2, &cols);
            if b1 == 47 {
                identical_profile_example(&cols);
            }
            levels += 1;
        }
        assert_eq!(levels, 8);
    }
}
fn main() {
    study::run();
}
