// Fixed-divisor normalized CRT union. Full and prepared variants stop at identical prefixes.
use std::env;
use std::hint::black_box;
use std::io::{self, BufRead, Write};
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
#[derive(Clone, Copy)]
struct Poly {
    zero: i64,
    first: i64,
    second: i64,
}
impl Poly {
    fn at(self, i: usize) -> i64 {
        let x = i as i64;
        self.zero + self.first * x + self.second * (x * (x - 1) / 2)
    }
}
#[derive(Clone)]
struct Power {
    value: usize,
    period: usize,
    roots: Vec<usize>,
}

fn gcd(mut a: i64, mut b: i64) -> i64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a.abs()
}

fn normalize(h: Half) -> Poly {
    let first = h.a * h.d * h.d + 2 * h.b * h.d;
    let second = 2 * h.a * h.d * h.d;
    let fixed = gcd(gcd(h.c, first), second);
    assert_eq!(fixed, 8);
    let p = Poly {
        zero: h.c / fixed,
        first: first / fixed,
        second: second / fixed,
    };
    // Every root enumerated in this panel is below the largest small prime
    // square. Bound the signed intermediates used in Poly::at on the domain.
    let limit = 4096i128;
    assert!(
        i128::from(p.zero).abs()
            + i128::from(p.first).abs() * limit
            + i128::from(p.second).abs() * limit * (limit + 1) / 2
            < i128::from(i64::MAX)
    );
    p
}

fn powers(poly: Poly, p: usize, t: usize) -> Vec<Power> {
    let mut q = p;
    let mut period = if p == 2 && poly.second % 2 != 0 {
        2 * p
    } else {
        p
    };
    let mut roots: Vec<_> = (0..period)
        .filter(|&v| poly.at(v) % q as i64 == 0)
        .collect();
    let mut out = Vec::new();
    while !roots.is_empty() {
        let mut children = Vec::new();
        if q < t {
            for &r in &roots {
                for cand in (r..period * p).step_by(period) {
                    assert!(cand < 4096);
                    if poly.at(cand) % (q * p) as i64 == 0 {
                        children.push(cand);
                    }
                }
            }
        }
        out.push(Power {
            value: q,
            period,
            roots,
        });
        if q >= t {
            break;
        }
        q *= p;
        period *= p;
        roots = children;
    }
    out
}

fn inverse(a: usize, q: usize) -> usize {
    if a == 1 {
        return 1;
    }
    let (mut r, mut s, mut h, mut k) = (q as i64, (a % q) as i64, 0, 1);
    while s != 0 {
        let quotient = r / s;
        (r, s) = (s, r % s);
        (h, k) = (k, h - quotient * k);
    }
    assert_eq!(r, 1);
    h.rem_euclid(q as i64) as usize
}

fn join(
    lists: &[Vec<Power>],
    threshold: usize,
    weight: usize,
    period: usize,
    roots: &[usize],
    output: &mut Vec<(usize, usize)>,
) {
    for i in 0..lists.len() {
        for pow in &lists[i] {
            let new_weight = weight * pow.value;
            let new_period = period * pow.period;
            let q = pow.period;
            let inv = inverse(period, q);
            let mut children = Vec::new();
            for &r in roots {
                let rem = r % q;
                for &v in &pow.roots {
                    let root = r + period * ((v + q - rem) * inv % q);
                    if new_weight >= threshold {
                        output.push((root, new_period));
                    } else {
                        children.push(root);
                    }
                }
            }
            if new_weight >= threshold {
                break;
            }
            join(
                &lists[..i],
                threshold,
                new_weight,
                new_period,
                &children,
                output,
            );
        }
    }
}
type Plan = Vec<(usize, usize)>;

fn plan(halves: &[Half], ps: &[usize], t: usize) -> Vec<Plan> {
    let mut result = Vec::new();
    let mut prior = None;
    let mut classes = Vec::new();
    for &h in halves {
        let key = (h.a, h.b, h.c, h.d);
        if prior != Some(key) {
            let poly = normalize(h);
            let entries: Vec<_> = ps.iter().map(|&p| powers(poly, p, t)).collect();
            classes.clear();
            join(&entries, t, 1, 1, &[0], &mut classes);
            prior = Some(key);
        }
        let mut half = Vec::with_capacity(classes.len());
        for &(root, period) in &classes {
            let start = if h.sign > 0 { root } else { period - 1 - root };
            if start < h.width {
                half.push((start, period));
            }
        }
        result.push(half);
    }
    result
}

fn masks() -> [[u64; 64]; 65] {
    let mut masks = [[0; 64]; 65];
    for (step, arr) in masks.iter_mut().enumerate().skip(1) {
        for i in 0..64 {
            arr[i % step] |= 1u64 << i;
        }
    }
    masks
}

fn paint(halves: &[Half], plans: &[Plan], table: &[[u64; 64]; 65]) -> Vec<Vec<u64>> {
    let mut result = Vec::new();
    for (&h, plan) in halves.iter().zip(plans) {
        let mut bits = vec![0; h.width.div_ceil(64)];
        for &(start, step) in plan {
            if step <= 32 {
                let mut r = start;
                let delta = step - 64 % step;
                for word in &mut bits {
                    *word |= table[step][r];
                    r += delta;
                    if r >= step {
                        r -= step;
                    }
                }
            } else {
                for i in (start..h.width).step_by(step) {
                    bits[i / 64] |= 1u64 << (i % 64);
                }
            }
        }
        if h.width % 64 != 0 {
            *bits.last_mut().unwrap() &= (1u64 << (h.width % 64)) - 1;
        }
        result.push(bits);
    }
    result
}

fn main() {
    let args: Vec<_> = env::args().collect();
    let prep = args[1] == "prepared";
    let emit = args[1] == "emit";
    assert!(prep || emit || args[1] == "full");
    let y: usize = args[2].parse().unwrap();
    let t: usize = args[3].parse().unwrap();
    assert!((16..=512).contains(&t) && t % 8 == 0 && y <= 127);
    let table = masks();
    let mut id = String::new();
    let mut halves = Vec::new();
    let mut primes = Vec::new();
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut fields = line.split_ascii_whitespace();
        match fields.next().unwrap() {
            "C" => {
                id = fields.next().unwrap().to_owned();
                fields.next().unwrap();
                primes = fields
                    .map(|p| p.parse::<usize>().unwrap())
                    .take_while(|&p| p <= y)
                    .collect();
                halves.clear();
            }
            "H" => {
                let v: Vec<i64> = fields.map(|s| s.parse().unwrap()).collect();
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
                let ready = if prep {
                    Some(plan(&halves, &primes, t / 8))
                } else {
                    None
                };
                let tick = Instant::now();
                let paid;
                let classes = if let Some(ref v) = ready {
                    v
                } else {
                    paid = plan(&halves, &primes, t / 8);
                    &paid
                };
                let bits = black_box(paint(&halves, classes, &table));
                let ns = tick.elapsed().as_nanos();
                if emit {
                    let mut stream = io::BufWriter::new(io::stdout().lock());
                    for (h, words) in halves.iter().zip(bits.iter()) {
                        for i in 0..h.width {
                            stream
                                .write_all(&[((words[i / 64] >> (i % 64)) & 1) as u8])
                                .unwrap();
                        }
                    }
                    continue;
                }
                let (mut prefix, mut count, mut sum) = (0, 0, 0);
                for (&h, bytes) in halves.iter().zip(bits) {
                    for (j, mut word) in bytes.into_iter().enumerate() {
                        while word != 0 {
                            count += 1;
                            sum += prefix + 64 * j + word.trailing_zeros() as usize + 1;
                            word &= word - 1;
                        }
                    }
                    prefix += h.width;
                }
                println!("{id} {ns} {count} {sum}");
            }
            _ => panic!("invalid frame"),
        }
    }
}
