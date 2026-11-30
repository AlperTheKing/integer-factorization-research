// Enumerate positions whose factor from native primes <= y is at least threshold.
use std::env;
use std::io::{self, BufRead, BufWriter, Write};
use std::time::Instant;

#[derive(Clone, Copy)]
struct Half {
    sign: i64,
    width: usize,
    d: i64,
    a: i64,
    b: i64,
    c: i64,
}
impl Half {
    fn value(&self, i: usize) -> i128 {
        let x = if self.sign > 0 {
            i as i128
        } else {
            -1 - i as i128
        };
        let z = x * i128::from(self.d);
        (i128::from(self.a) * z + 2 * i128::from(self.b)) * z + i128::from(self.c)
    }
}

const CUTOFFS: [usize; 4] = [13, 31, 61, 127];
fn reference(half: Half, primes: &[usize], output: &mut impl Write) {
    for x in 0..half.width {
        let mut rest = half.value(x).unsigned_abs();
        assert_ne!(rest, 0);
        let mut smooth = 1u128;
        let mut iter = primes.iter().peekable();
        let mut stats = [0u8; 4];
        for (j, y) in CUTOFFS.iter().enumerate() {
            while let Some(&&p) = iter.peek() {
                if p > *y {
                    break;
                }
                while rest % p as u128 == 0 {
                    rest /= p as u128;
                    smooth *= p as u128;
                }
                iter.next();
            }
            stats[j] = smooth.ilog2() as u8;
        }
        output.write_all(&stats).unwrap();
    }
}

#[derive(Default)]
struct Cost {
    base_tests: usize,
    lift_tests: usize,
    inversions: usize,
    joins: usize,
    classes: usize,
    nonempty: usize,
    visits: usize,
}

struct Power {
    q: usize,
    roots: Vec<usize>,
}

fn powers(half: Half, p: usize, threshold: usize, cost: &mut Cost) -> Vec<Power> {
    let mut result = Vec::new();
    let mut q = p;
    let mut roots: Vec<_> = (0..p).filter(|&i| half.value(i) % p as i128 == 0).collect();
    cost.base_tests += p;
    while !roots.is_empty() {
        let mut lifted = Vec::new();
        if q < threshold {
            for &r in &roots {
                for child in (r..q * p).step_by(q) {
                    cost.lift_tests += 1;
                    if half.value(child) % (q * p) as i128 == 0 {
                        lifted.push(child);
                    }
                }
            }
        }
        result.push(Power { q, roots });
        if q >= threshold {
            break;
        }
        q *= p;
        roots = lifted;
    }
    result
}

fn inverse(m: usize, q: usize) -> usize {
    let (mut a, mut b) = (q as i64, (m % q) as i64);
    let (mut s, mut t) = (0, 1);
    while b != 0 {
        let quotient = a / b;
        (a, b) = (b, a % b);
        (s, t) = (t, s - quotient * t);
    }
    assert_eq!(a, 1);
    s.rem_euclid(q as i64) as usize
}

fn visit(
    lists: &[Vec<Power>],
    threshold: usize,
    m: usize,
    roots: &[usize],
    marks: &mut [u8],
    cost: &mut Cost,
) {
    for i in 0..lists.len() {
        for power in &lists[i] {
            let q = power.q;
            let inv = inverse(m, q);
            cost.inversions += 1;
            let step = m * q;
            let mut child = Vec::new();
            for &r in roots {
                let residue = r % q;
                for &v in &power.roots {
                    cost.joins += 1;
                    let s = r + m * ((v + q - residue) * inv % q);
                    if step >= threshold {
                        cost.classes += 1;
                        if s < marks.len() {
                            cost.nonempty += 1;
                        }
                        for pos in (s..marks.len()).step_by(step) {
                            marks[pos] = 1;
                            cost.visits += 1;
                        }
                    } else if s < marks.len() {
                        child.push(s);
                    }
                }
            }
            if step >= threshold {
                break;
            }
            if !child.is_empty() {
                visit(&lists[..i], threshold, step, &child, marks, cost);
            }
        }
    }
}

fn main() {
    let args: Vec<_> = env::args().collect();
    let dense = args[1] == "reference";
    let y = if dense { 0 } else { args[2].parse().unwrap() };
    let t = if dense { 0 } else { args[3].parse().unwrap() };
    let quiet = args[1] == "time";
    assert!(dense || (t >= 2 && y >= 2));
    let mut out = BufWriter::new(io::stdout().lock());
    let mut primes = Vec::new();
    let mut halves = Vec::new();
    let mut id = String::new();
    for l in io::stdin().lock().lines() {
        let line = l.unwrap();
        let mut f = line.split_ascii_whitespace();
        match f.next().unwrap() {
            "C" => {
                id = f.next().unwrap().to_owned();
                f.next().unwrap();
                primes = f.map(|s| s.parse().unwrap()).collect();
                halves.clear();
            }
            "H" => {
                let v: Vec<i64> = f.map(|x| x.parse().unwrap()).collect();
                halves.push(Half {
                    sign: v[0],
                    width: v[1] as usize,
                    d: v[2],
                    a: v[3],
                    b: v[4],
                    c: v[5],
                });
            }
            "E" => {
                let mut cost = Cost::default();
                let mut packed = Vec::new();
                let start = Instant::now();
                for &h in &halves {
                    if dense {
                        reference(h, &primes, &mut out);
                        continue;
                    }
                    let mut bitmap = vec![0; h.width];
                    let lists: Vec<_> = primes
                        .iter()
                        .take_while(|&&p| p <= y)
                        .map(|&p| powers(h, p, t, &mut cost))
                        .collect();
                    visit(&lists, t, 1, &[0], &mut bitmap, &mut cost);
                    packed.extend_from_slice(&bitmap);
                }
                if !dense {
                    let ns = start.elapsed().as_nanos();
                    let count = packed.iter().filter(|&&b| b != 0).count();
                    let check: usize = packed
                        .iter()
                        .enumerate()
                        .filter(|&(_, v)| *v != 0)
                        .map(|(i, _)| i + 1)
                        .sum();
                    if quiet {
                        writeln!(
                            out,
                            "{id} {ns} {count} {check} {} {} {} {} {} {} {}",
                            cost.base_tests,
                            cost.lift_tests,
                            cost.inversions,
                            cost.joins,
                            cost.classes,
                            cost.nonempty,
                            cost.visits
                        )
                        .unwrap();
                    } else {
                        out.write_all(&packed).unwrap();
                    }
                }
            }
            _ => panic!("invalid frame"),
        }
    }
}
