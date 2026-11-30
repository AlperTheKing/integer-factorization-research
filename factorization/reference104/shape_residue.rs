// Exact shape classification using only a small residue of a synthetic product.
const MODULUS: usize = 1155;
const MAX_BITS: usize = 22;

fn primes(limit: usize) -> Vec<u32> {
    let mut prime = vec![true; limit];
    prime[0] = false;
    prime[1] = false;
    for p in 2..limit {
        if p * p >= limit {
            break;
        }
        if prime[p] {
            for multiple in (p * p..limit).step_by(p) {
                prime[multiple] = false;
            }
        }
    }
    (2..limit).filter(|&p| prime[p]).map(|p| p as u32).collect()
}

fn band(primes: &[u32], bits: usize) -> &[u32] {
    let low = primes.partition_point(|&p| p < 1 << (bits - 1));
    let high = primes.partition_point(|&p| p < 1 << bits);
    &primes[low..high]
}

fn histogram(primes: &[u32], width: usize, small: usize) -> Vec<u64> {
    let large = width - small;
    let balanced = small == large;
    let qs = band(primes, large);
    let mut first = qs.len();
    let mut counts = vec![0u64; MODULUS];
    let mut products = vec![0u64; MODULUS];
    let threshold = 1u64 << (width - 1);
    for &p in band(primes, small) {
        while first > 0 && u64::from(qs[first - 1]) * u64::from(p) >= threshold {
            first -= 1;
            counts[qs[first] as usize % MODULUS] += 1;
        }
        let pr = p as usize % MODULUS;
        for (r, count) in counts.iter().enumerate() {
            products[pr * r % MODULUS] += count;
        }
        if balanced && u64::from(p) * u64::from(p) >= threshold {
            products[pr * pr % MODULUS] -= 1;
        }
    }
    if balanced {
        for count in &mut products {
            assert_eq!(*count % 2, 0);
            *count /= 2;
        }
    }
    products
}

fn direct(primes: &[u32], width: usize, small: usize) -> Vec<u64> {
    let mut bins = vec![0u64; MODULUS];
    for &p in band(primes, small) {
        for &q in band(primes, width - small) {
            let n = u64::from(p) * u64::from(q);
            if p < q && n.ilog2() as usize + 1 == width {
                bins[(n % MODULUS as u64) as usize] += 1;
            }
        }
    }
    bins
}

fn total_pairs(primes: &[u32], width: usize, small: usize) -> u64 {
    let qs = band(primes, width - small);
    let mut pairs = 0;
    for &p in band(primes, small) {
        let first =
            qs.partition_point(|&q| q <= p || u64::from(p) * u64::from(q) < 1 << (width - 1));
        pairs += (qs.len() - first) as u64;
    }
    pairs
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn display(width: usize, modulus: usize, fine: &[Vec<u64>]) {
    assert_eq!(MODULUS % modulus, 0);
    let mut totals = Vec::new();
    let mut groups = Vec::new();
    for histogram in fine {
        let mut coarse = vec![0u64; modulus];
        for (i, &v) in histogram.iter().enumerate() {
            coarse[i % modulus] += v;
        }
        totals.push(u128::from(coarse.iter().sum::<u64>()));
        groups.push(coarse);
    }
    let common: u128 = totals.iter().product();
    let mut wins = [0u128; 3];
    for r in 0..modulus {
        let mass = |j: usize| (common / totals[j]) * u128::from(groups[j][r]);
        let (a, b, c) = (mass(0), mass(1), mass(2)); // c is the equal-width shape.
        wins[0] += a.max(b).max(c);
        wins[1] += (a + b).max(2 * c);
        wins[2] += (a + b).max(c);
    }
    let names = ["three_equal", "binary_equal", "binary_balanced_one_third"];
    let denominators = [3 * common, 4 * common, 3 * common];
    for ((label, numerator), denom) in names.into_iter().zip(wins).zip(denominators) {
        let factor = gcd(numerator, denom);
        println!(
            "{width}\t{modulus}\t{label}\t{}\t{}\t{}\t{}\t{}\t{:.9}",
            totals[0],
            totals[1],
            totals[2],
            numerator / factor,
            denom / factor,
            numerator as f64 / denom as f64
        );
    }
}

fn main() {
    let primes = primes(1 << MAX_BITS);
    for w in (14..=24).step_by(2) {
        for small in (w / 2 - 3)..=w / 2 {
            assert_eq!(histogram(&primes, w, small), direct(&primes, w, small));
        }
    }
    println!("product_bits\tmodulus\tprior\tpairs_w4\tpairs_w2\tpairs_equal\taccuracy_num\taccuracy_den\taccuracy");
    for w in [28, 32, 36] {
        let hist: Vec<_> = [4, 2, 0]
            .into_iter()
            .map(|offset| {
                let small = w / 2 - offset;
                let bins = histogram(&primes, w, small);
                assert_eq!(bins.iter().sum::<u64>(), total_pairs(&primes, w, small));
                if w == 28 {
                    assert_eq!(bins, direct(&primes, w, small));
                }
                bins
            })
            .collect();
        for m in [3, 15, 105, MODULUS] {
            display(w, m, &hist);
        }
    }
}
