use std::collections::{BTreeMap, BTreeSet};
use std::fs;
type Sample = (u64, u64);
fn prime(n: u64) -> bool {
    n > 1 && (2..=n.isqrt()).all(|d| n % d != 0)
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let labels = fs::read_to_string(&args[1]).unwrap();
    let mut expected = BTreeMap::new();
    for l in labels.lines().skip(1) {
        let v: Vec<u64> = l.split('\t').map(|s| s.parse().unwrap()).collect();
        assert!(v[2] < v[3] && prime(v[2]) && prime(v[3]) && v[2] * v[3] == v[1]);
        assert!(expected.insert(v[1], (v[0], v[2], v[3])).is_none());
    }
    assert_eq!(expected.len(), 30);
    let raw = fs::read_to_string(&args[2]).unwrap();
    let mut results = BTreeMap::<(u64, String), [Option<Sample>; 3]>::new();
    let mut sources = BTreeMap::new();
    let mut slots = BTreeSet::new();
    for l in raw.lines().skip(1) {
        let v: Vec<_> = l.split('\t').collect();
        let val = |i: usize| v[i].parse::<u64>().unwrap();
        let (j, slot, n) = (val(0) as usize, val(1), val(3));
        assert_eq!(expected[&n], (val(2), val(5), val(6)));
        assert!(val(9) <= val(10));
        assert!(slots.insert((j, n, slot)));
        let key = (n, v[4].to_string());
        let prior = sources.insert(key.clone(), (v[7], v[8]));
        assert!(prior.is_none() || prior == Some((v[7], v[8])));
        assert!(results.entry(key).or_insert([None; 3])[j]
            .replace((val(9), val(10)))
            .is_none());
    }
    assert_eq!(slots.len(), 270);
    assert_eq!(results.len(), 90);
    for width in [48, 56, 60, 0] {
        let mut edwards_pass = [(0f64, 0f64); 3];
        for arm in ["Edwards", "scalar", "RM"] {
            let (mut cases, mut hits, mut e, mut t) = (0usize, 0usize, 0u64, 0u64);
            let mut passes = [(0f64, 0f64); 3];
            for ((n, name), v) in &results {
                if name != arm || (width != 0 && expected[n].0 != width) {
                    continue;
                }
                let source = sources[&(*n, name.to_owned())];
                hits +=
                    usize::from(source.0 == "probe" || (arm == "Edwards" && source.0 == "Edwards"));
                let samples = v.map(Option::unwrap);
                for (p, (ex, inc)) in samples.into_iter().enumerate() {
                    passes[p].0 += ex as f64;
                    passes[p].1 += inc as f64;
                }
                let mut es = samples.map(|s| s.0);
                es.sort();
                let mut ts = samples.map(|s| s.1);
                ts.sort();
                e += es[1];
                t += ts[1];
                cases += 1;
            }
            if arm == "Edwards" {
                edwards_pass = passes
            }
            let unit = cases as f64 * 1000.;
            print!("width={width} arm={arm} hits={hits}/{cases} extract_us={:.3} inclusive_us={:.3} pass_extract/inclusive_ratio_vs_Edwards=",e as f64/unit,t as f64/unit);
            for k in 0..3 {
                print!(
                    " {:.3}/{:.3}",
                    passes[k].0 / edwards_pass[k].0,
                    passes[k].1 / edwards_pass[k].1
                );
            }
            println!();
        }
    }
}
