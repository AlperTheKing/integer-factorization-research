// Exact small-input reference for a weighted binary multiplication network.
// This deliberately enumerates consistent columns; it is not the fast tensor evaluator.
type Word = u128;

#[derive(Debug, Eq, PartialEq)]
struct Moments {
    count: Word,
    sum: Word,
    sum_squares: Word,
}

struct Counter {
    n: Word,
    upper_bit: Word,
    radix: Word,
    mask: Word,
}

impl Counter {
    fn new(n: Word) -> Self {
        assert!((2..=1_000_000).contains(&n));
        let bits = Word::BITS - n.leading_zeros();
        let radix = 1u128 << (2 * bits + 2);
        let mask = radix.pow(3) - 1;
        Self {
            n,
            upper_bit: 1 << bits,
            radix,
            mask,
        }
    }

    // Each accepting ordered pair contributes one product of local scalar weights.
    fn column_sum(&self, bit: Word, x: Word, y: Word) -> Word {
        if bit == self.upper_bit {
            return Word::from(x * y == self.n);
        }
        let next_bit = bit * 2;
        let low_mask = next_bit - 1;
        let mut total = 0u128;
        for x_digit in [0, bit] {
            let next_x = x + x_digit;
            let v = x_digit * self.radix;
            let weight = 1u128
                .wrapping_add(2 * v)
                .wrapping_add(2u128.wrapping_mul(v.wrapping_mul(v)));
            for y_digit in [0, bit] {
                let next_y = y + y_digit;
                let product = next_x * next_y;
                if product > self.n || (product & low_mask) != (self.n & low_mask) {
                    continue;
                }
                let child = self.column_sum(next_bit, next_x, next_y);
                total = total.wrapping_add(weight.wrapping_mul(child)) & self.mask;
            }
        }
        total
    }

    fn run(&self) -> Moments {
        let packed = self.column_sum(1, 0, 0);
        let first = (packed / self.radix) % self.radix;
        let second = packed / self.radix.pow(2);
        assert_eq!((first % 2, second % 2), (0, 0));
        Moments {
            count: packed % self.radix,
            sum: first / 2,
            sum_squares: second / 2,
        }
    }
}

fn pair_with_sum(product: Word, sum: Word) -> (Word, Word) {
    let delta = sum.pow(2) - 4 * product;
    let root = delta.isqrt();
    assert_eq!(root.pow(2), delta);
    assert_eq!((sum - root) % 2, 0);
    let low = (sum - root) / 2;
    let high = (sum + root) / 2;
    assert_eq!(low * high, product);
    (low, high)
}

// Proper pairs omit (1,n). A square's diagonal pair is known from n itself.
fn decode(n: Word, m: &Moments) -> Option<Vec<(Word, Word)>> {
    let root = n.isqrt();
    let diag = Word::from(root * root == n);
    let count = (m.count - 2 - diag) / 2;
    let first = m.sum - 1 - n - diag * root;
    let second = m.sum_squares - 1 - n * n - diag * root * root;
    let mut pairs = match count {
        0 => Vec::new(),
        1 => vec![pair_with_sum(n, first)],
        2 => {
            let product = (first.pow(2) - second - 4 * n) / 2;
            let (s, t) = pair_with_sum(product, first);
            vec![pair_with_sum(n, s), pair_with_sum(n, t)]
        }
        _ => return None,
    };
    if diag == 1 {
        pairs.push((root, root));
    }
    pairs.sort_unstable();
    Some(pairs)
}

fn main() {
    let mut classes = [0usize; 4];
    let mut semiprimes = 0;
    for n in 2..=10_000 {
        let m = Counter::new(n).run();
        let mut expected = Moments {
            count: 0,
            sum: 0,
            sum_squares: 0,
        };
        let mut pairs = Vec::new();
        for x in 1..=n.isqrt() {
            if n % x != 0 {
                continue;
            }
            let y = n / x;
            expected.count += 1;
            expected.sum += x;
            expected.sum_squares += x * x;
            if x != y {
                expected.count += 1;
                expected.sum += y;
                expected.sum_squares += y * y;
            }
            if x > 1 {
                pairs.push((x, y));
            }
        }
        assert_eq!(m, expected, "weighted multiplication differs at {n}");
        let off_diagonal = pairs.iter().filter(|(x, y)| x != y).count();
        classes[off_diagonal.min(3)] += 1;
        if let Some(found) = decode(n, &m) {
            assert_eq!(found, pairs, "pair reconstruction differs at {n}");
        } else {
            assert!(off_diagonal > 2);
        }
        // Four divisors also covers prime cubes. Exclude them for this diagnostic.
        if m.count == 4 && pairs[0].0.pow(2) != pairs[0].1 {
            semiprimes += 1;
        }
    }
    println!("interval=2..=10000 matched_divisor_moment_triples=9999");
    println!("proper_off_diagonal_pairs_0_1_2_more={classes:?}");
    println!("distinct_prime_semiprimes={semiprimes}");
    for n in [12, 77, 144] {
        let m = Counter::new(n).run();
        println!("n={n} moments={m:?} decoded={:?}", decode(n, &m));
    }
}
