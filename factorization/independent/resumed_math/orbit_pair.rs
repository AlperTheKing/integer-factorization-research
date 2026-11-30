//! Evaluate a pair of class-number-two CM roots using a published small level table.
use std::env;
use std::fs;

type Pair = (i64, i64);

struct Ring {
    n: i64,
    a: i64,
    b: i64,
}

impl Ring {
    // x^2 = -a x - b. All residues are in [0,n).
    fn mul(&self, u: Pair, v: Pair) -> Pair {
        let t = u.1 * v.1;
        (
            (u.0 * v.0 - self.b * t).rem_euclid(self.n),
            (u.0 * v.1 + u.1 * v.0 - self.a * t).rem_euclid(self.n),
        )
    }

    fn scaled_sum(&self, sum: Pair, c: i64, term: Pair) -> Pair {
        ((sum.0 + c * term.0) % self.n, (sum.1 + c * term.1) % self.n)
    }

    fn norm(&self, t: Pair) -> i64 {
        (t.0 * t.0 - self.a * t.0 * t.1 + self.b * t.1 * t.1).rem_euclid(self.n)
    }

    fn evaluate(&self, degree: usize, terms: &[(usize, usize, i64)]) -> (i64, i64, i64) {
        let mut left = vec![(1, 0)];
        let mut right = vec![(1, 0)];
        for i in 0..degree {
            left.push(self.mul(left[i], (0, 1)));
            right.push(self.mul(right[i], ((-self.a).rem_euclid(self.n), -1)));
        }
        let (mut diag, mut off) = ((0, 0), (0, 0));
        for &(i, j, c) in terms {
            diag = self.scaled_sum(diag, c, self.mul(left[i], left[j]));
            off = self.scaled_sum(off, c, self.mul(left[i], right[j]));
            if i != j {
                diag = self.scaled_sum(diag, c, self.mul(left[j], left[i]));
                off = self.scaled_sum(off, c, self.mul(left[j], right[i]));
            }
        }
        // Symmetry makes Phi(x,x') an integer before reducing modulo n.
        assert_eq!(off.1, 0);
        let diagonal_norm = self.norm(diag);
        (diagonal_norm, off.0, diagonal_norm * off.0 * off.0 % self.n)
    }
}

fn decimal_residue(text: &str, n: i64) -> i64 {
    let mut t = 0;
    for b in text.trim_start_matches('-').bytes() {
        assert!(b.is_ascii_digit());
        t = (10 * t + i64::from(b - b'0')) % n;
    }
    if text.starts_with('-') {
        (-t).rem_euclid(n)
    } else {
        t
    }
}

fn main() {
    let args: Vec<_> = env::args().collect();
    assert_eq!(
        args.len(),
        4,
        "usage: orbit-pair small-level table.txt class2.tsv"
    );
    let n = args[1].parse::<i64>().unwrap();
    assert!((2..=300).contains(&n));
    let mut terms = Vec::new();
    let mut degree = 0;
    for line in fs::read_to_string(&args[2]).unwrap().lines() {
        let (ij, coeff) = line.split_once(' ').unwrap();
        let (i, j) = ij.trim_matches(['[', ']']).split_once(',').unwrap();
        let i = i.parse::<usize>().unwrap();
        let j = j.parse::<usize>().unwrap();
        assert!(j <= i);
        degree = degree.max(i);
        terms.push((i, j, decimal_residue(coeff.trim(), n)));
    }
    assert_eq!(terms.last(), Some(&(degree, 0, 1)));
    println!("n\tD\tdiagonal_norm_mod_n\toff_diagonal_mod_n\torbit_norm_mod_n");
    for line in fs::read_to_string(&args[3]).unwrap().lines().skip(1) {
        let fields: Vec<_> = line.split('\t').collect();
        let ring = Ring {
            n,
            a: decimal_residue(fields[1], n),
            b: decimal_residue(fields[2], n),
        };
        let (d, cross, all) = ring.evaluate(degree, &terms);
        println!("{n}\t{}\t{d}\t{cross}\t{all}", fields[0]);
    }
}
