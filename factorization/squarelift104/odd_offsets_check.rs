// Exact, independent local obstructions to t^d - s^d = k*N on a bounded panel.
use std::collections::BTreeSet;
use std::io::{self, BufRead};

const K_MAX: usize = 4096;
const PRIME_LIMIT: usize = 1021;

fn pow_mod(mut x: usize, mut e: usize, r: usize) -> usize {
    let mut y = 1;
    while e != 0 {
        if e & 1 == 1 {
            y = y * x % r;
        }
        x = x * x % r;
        e >>= 1;
    }
    y
}

struct Filter {
    r: usize,
    regular_image: Vec<bool>,
    ramified_image: Vec<bool>,
    inverse_scale: Vec<usize>,
}

impl Filter {
    fn new(r: usize, d: usize) -> Self {
        let mut regular_image = vec![false; r];
        let mut ramified_image = vec![false; r];
        let mut inverse_scale = vec![1; r];
        for a in 0..r {
            let y = (r + pow_mod(a + 1, d, r) - pow_mod(a, d, r)) % r;
            regular_image[y] = true;
            ramified_image[d * pow_mod(a, d - 1, r) % r] = true;
            if a > 0 {
                inverse_scale[a] = pow_mod(pow_mod(a, r - 2, r), d - 1, r);
            }
        }
        Self {
            r,
            regular_image,
            ramified_image,
            inverse_scale,
        }
    }

    fn permits(&self, n_residue: usize, g: usize, m: usize) -> bool {
        let gap = g % self.r;
        let target = (m % self.r) * n_residue % self.r;
        if gap == 0 {
            self.ramified_image[target]
        } else {
            self.regular_image[target * self.inverse_scale[gap] % self.r]
        }
    }
}

fn primes() -> Vec<usize> {
    (2..=PRIME_LIMIT)
        .filter(|&r| (2..).take_while(|i| i * i <= r).all(|i| r % i != 0))
        .collect()
}

fn panel(input: impl BufRead) -> Vec<u128> {
    let mut lines = input.lines();
    assert_eq!(
        lines.next().unwrap().unwrap(),
        "seed\tid\tbits\tn_hex\tp_hex\tq_hex"
    );
    let mut seen = BTreeSet::new();
    let mut ns = Vec::new();
    for line in lines {
        let line = line.unwrap();
        let cols: Vec<_> = line.split('\t').collect();
        assert_eq!(cols.len(), 6);
        let bits = cols[2].parse::<u32>().unwrap();
        let read = |s: &str| u128::from_str_radix(s, 16).unwrap();
        let (n, p, q) = (read(cols[3]), read(cols[4]), read(cols[5]));
        assert!((72..=104).contains(&bits) && n.ilog2() + 1 == bits);
        assert!(p < q && q < 1u128 << 55 && p * q == n && q <= 4 * p);
        // p^3>4*K_MAX*N, rewritten to fit in u128.
        assert!(p * p > 4 * K_MAX as u128 * q);
        assert!(seen.insert(n));
        ns.push(n);
    }
    assert_eq!(ns.len(), 132);
    ns
}

fn main() {
    let ns = panel(io::stdin().lock());
    let primes = primes();
    let pairs: Vec<_> = (1..=K_MAX)
        .flat_map(|m| (1..=K_MAX / m).map(move |g| (g as u16, m as u16)))
        .collect();
    assert_eq!(pairs.len(), 34720);
    println!("degree\tprime\tprevious\tfirst_excluded\tsurviving");
    for d in [3, 5, 7] {
        let filters: Vec<_> = primes.iter().map(|&r| Filter::new(r, d)).collect();
        let mut excluded = vec![0; filters.len()];
        for &n in &ns {
            let mut left = pairs.clone();
            for (j, f) in filters.iter().enumerate() {
                let old = left.len();
                let nr = (n % f.r as u128) as usize;
                left.retain(|&(g, m)| f.permits(nr, usize::from(g), usize::from(m)));
                excluded[j] += old - left.len();
                if left.is_empty() {
                    break;
                }
            }
            assert!(
                left.is_empty(),
                "unresolved local candidates at N={n:x}, d={d}: {left:?}"
            );
        }
        let mut remaining = pairs.len() * ns.len();
        for (&r, count) in primes.iter().zip(excluded) {
            println!("{d}\t{r}\t{remaining}\t{count}\t{}", remaining - count);
            remaining -= count;
            if remaining == 0 {
                break;
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    // Direct binomial expansion does not divide a residue by g.
    fn value(s: i32, g: usize, d: usize, r: usize) -> usize {
        let a = s.rem_euclid(r as i32) as usize;
        let mut total = 0;
        let mut binom = 1;
        for i in 1..=d {
            binom = binom * (d + 1 - i) / i;
            total = (total + binom * pow_mod(g % r, i - 1, r) * pow_mod(a, d - i, r)) % r;
        }
        total
    }

    #[test]
    fn match_direct_images_and_signed_solutions() {
        for d in [3, 5, 7] {
            for r in primes() {
                let f = Filter::new(r, d);
                for g in [1, 2, 3, 6, r, 2 * r] {
                    for s in [-19, -6, -1, 0, 1, 8, 23] {
                        assert!(f.permits(value(s, g, d, r), g, 1));
                    }
                }
                if r > 43 {
                    continue;
                }
                for g in 1..=2 * r {
                    let mut direct = vec![false; r];
                    for s in 0..r {
                        direct[value(s as i32, g, d, r)] = true;
                    }
                    for a in 0..r {
                        for m in [1, 2, 3, r] {
                            assert_eq!(f.permits(a, g, m), direct[a * m % r]);
                        }
                    }
                }
            }
        }
    }
}
