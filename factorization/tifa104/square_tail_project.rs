//! Time a scalar extended byte sieve with number-specific root setup and projection.
//! Only the static prime tables, native SIQS polynomials and ideal stopping point are free.
use std::hint::black_box;
use std::io::{self, Read};
use std::time::Instant;

struct Prime {
    p: u32,
    recip: u64,
    word: u32,
    weight: u8,
    root: Vec<u16>,
    inverse: Vec<u16>,
}

impl Prime {
    fn new(p: u32) -> Self {
        let mut root = vec![u16::MAX; p as usize];
        let mut inverse = vec![0u16; p as usize];
        for x in 0..=p / 2 {
            root[(x * x % p) as usize] = x as u16;
        }
        inverse[1] = 1;
        for x in 2..p {
            inverse[x as usize] = (p - (p / x) * u32::from(inverse[(p % x) as usize]) % p) as u16;
        }
        Self {
            p,
            recip: (1u64 << 32) / u64::from(p),
            word: ((1u64 << 32) % u64::from(p)) as u32,
            weight: p.ilog2() as u8,
            root,
            inverse,
        }
    }
    #[inline(always)]
    fn reduce(&self, x: u32) -> u32 {
        let approx = (u64::from(x) * self.recip) >> 32;
        let r = x - (approx as u32) * self.p;
        if r >= self.p {
            r - self.p
        } else {
            r
        }
    }
    #[inline(always)]
    fn rem64(&self, x: u64) -> u32 {
        let low = self.reduce(x as u32);
        let hi = (x >> 32) as u32;
        if hi == 0 {
            return low;
        }
        self.reduce(self.reduce(hi) * self.word + low)
    }
    fn rem96(&self, x: u128) -> u32 {
        let hi = self.reduce((x >> 64) as u32);
        let mid = self.reduce((x >> 32) as u32);
        let lo = self.reduce(x as u32);
        self.reduce(self.reduce(hi * self.word + mid) * self.word + lo)
    }
}

#[derive(Clone, Copy)]
struct Half {
    pos: bool,
    width: usize,
    d: u64,
    a: u64,
    b: i64,
    c: i128,
}

#[derive(Clone, Copy)]
struct Active {
    index: usize,
    root: u32,
    inv_a: u32,
    left: u32,
    right: u32,
    count: u8,
}

fn mark(buf: &mut [u8], start: u32, step: u32, weight: u8) {
    let mut i = start as usize;
    while i < buf.len() {
        buf[i] = buf[i].wrapping_add(weight);
        i += step as usize;
    }
}

fn score(
    kn: u128,
    halves: &[Half],
    primes: &[Prime],
    active: &mut Vec<Active>,
    buf: &mut [u8],
    check: bool,
) -> u64 {
    active.clear();
    for (index, prime) in primes.iter().enumerate() {
        let root = prime.root[prime.rem96(kn) as usize];
        if root != u16::MAX {
            active.push(Active {
                index,
                root: u32::from(root),
                inv_a: 0,
                left: 0,
                right: 0,
                count: 0,
            });
        }
    }
    let mut prev_a = 0;
    let mut prev_b = None;
    let mut checksum = 0;
    for h in halves {
        let a = h.d * h.a;
        let changed_a = prev_a != a;
        let changed_b = changed_a || prev_b != Some(h.b);
        let buf = &mut buf[..h.width];
        buf.fill(0);
        if changed_b {
            for item in active.iter_mut() {
                let prime = &primes[item.index];
                let p = prime.p;
                if changed_a {
                    item.inv_a = u32::from(prime.inverse[prime.rem64(a) as usize]);
                }
                let abs_b = prime.rem64(h.b.unsigned_abs());
                let b = if h.b < 0 && abs_b != 0 {
                    p - abs_b
                } else {
                    abs_b
                };
                if item.inv_a == 0 {
                    let affine = prime.reduce((2 * h.d as u32) * b);
                    assert!(affine != 0);
                    let c = (-h.c).rem_euclid(i128::from(p)) as u32;
                    item.left = prime.reduce(c * u32::from(prime.inverse[affine as usize]));
                    item.count = 1;
                } else {
                    let neg_b = p - b;
                    item.left = prime.reduce((neg_b + item.root) * item.inv_a);
                    item.right = prime.reduce((neg_b + p - item.root) * item.inv_a);
                    item.count = if item.root == 0 { 1 } else { 2 };
                }
            }
        }
        for item in active.iter() {
            let prime = &primes[item.index];
            let p = prime.p;
            let first = if h.pos { item.left } else { p - 1 - item.left };
            mark(buf, first, p, prime.weight);
            if item.count == 2 {
                let second = if h.pos {
                    item.right
                } else {
                    p - 1 - item.right
                };
                mark(buf, second, p, prime.weight);
            }
        }
        black_box(&mut *buf);
        if check {
            checksum += buf
                .iter()
                .enumerate()
                .map(|(i, &v)| (i as u64 + 1) * u64::from(v))
                .sum::<u64>();
        }
        prev_a = a;
        prev_b = Some(h.b);
    }
    checksum
}

fn main() {
    let mut primes = Vec::new();
    for p in 17u32..=16384 {
        if (2..=p.isqrt()).all(|d| p % d != 0) {
            primes.push(Prime::new(p));
        }
    }
    let mut active = Vec::with_capacity(primes.len());
    let mut buf = vec![0; 6000];
    let mut text = String::new();
    io::stdin().read_to_string(&mut text).unwrap();
    let mut halves = Vec::new();
    let mut kn = 0;
    let mut wanted = 0;
    let mut id = "";
    for line in text.lines() {
        let mut f = line.split_whitespace();
        match f.next().unwrap() {
            "C" => {
                id = f.next().unwrap();
                let n = u128::from_str_radix(id, 16).unwrap();
                kn = n * f.next().unwrap().parse::<u128>().unwrap();
                assert!(kn < 1u128 << 96);
                wanted = f.next().unwrap().parse::<u64>().unwrap();
                halves.clear();
            }
            "H" => halves.push(Half {
                pos: f.next().unwrap() == "1",
                width: f.next().unwrap().parse().unwrap(),
                d: f.next().unwrap().parse().unwrap(),
                a: f.next().unwrap().parse().unwrap(),
                b: f.next().unwrap().parse().unwrap(),
                c: f.next().unwrap().parse().unwrap(),
            }),
            "E" => {
                let start = Instant::now();
                score(kn, &halves, &primes, &mut active, &mut buf, false);
                let elapsed = start.elapsed().as_nanos();
                let c = score(kn, &halves, &primes, &mut active, &mut buf, true);
                assert_eq!(c, wanted);
                println!("{id}\t{elapsed}\t{c}");
            }
            _ => panic!("bad frame"),
        }
    }
}
