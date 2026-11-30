// Appended to the production Rust module by check.py for private-function coverage.
fn main() {
    let mut constructed = 0;
    let mut full_width = 0;
    for f in (3u128..=96).chain([
        (1u128 << 22) - 1, 1u128 << 28, (1u128 << 37) + 3, (1u128 << 54) - 1,
    ]) {
        let mut values: Vec<u128> = (1..=48).collect();
        values.extend([f - 1, f, f + 1, 4*f, 4*f + 1]);
        values.sort_unstable();
        values.dedup();
        for &a in &values {
            for &b in &values {
                for plus in [false, true] {
                    let left = f*a + 1;
                    let right = if plus { f*b - 1 } else { f*b + 1 };
                    let Some(n) = left.checked_mul(right) else { continue };
                    if n >= 1u128 << 112 { continue; }
                    assert!(!excludes_split(n, f, plus), "{n} {f} {a} {b} {plus}");
                    constructed += 1;
                    if n >= 1u128 << 81 { full_width += 1; }
                }
            }
        }
    }
    let mut direct = 0;
    let mut certified = [0usize; 2];
    let mut rejected = [0usize; 2];
    for n in (13u128..=8191).step_by(2) {
        let prime = (2..=n.isqrt()).all(|p| n % p != 0);
        for (i,plus) in [false,true].into_iter().enumerate() {
            let answer = prove_side(n,plus,0);
            if let Some(answer) = answer {
                assert_eq!(prime, answer, "{n} {plus}");
                if answer {certified[i] += 1;} else {rejected[i] += 1;}
            }
            direct += 1;
        }
    }
    println!("Constructed splits {constructed}, 82-112 bit splits {full_width}, unscreened sides {direct}, prime decisions {certified:?}, composite decisions {rejected:?}");
}
