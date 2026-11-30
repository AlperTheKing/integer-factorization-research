//! Enumerate exact bounded square classes at every coordinate of a supplied SIQS frame.
use std::io::{self, BufRead, BufWriter, Write};

const CAP: u32 = 131071;

fn primes() -> Vec<u32> {
    let mut sieve = vec![true; CAP as usize + 1];
    for p in 2..=CAP.isqrt() {
        if sieve[p as usize] {
            for i in (p * p..=CAP).step_by(p as usize) {
                sieve[i as usize] = false;
            }
        }
    }
    (2..=CAP).filter(|&i| sieve[i as usize]).collect()
}

fn mul(a: u32, b: u32, p: u32) -> u32 {
    (u64::from(a) * u64::from(b) % u64::from(p)) as u32
}

fn power(mut a: u32, mut e: u32, p: u32) -> u32 {
    let mut r = 1;
    while e > 0 {
        if e & 1 == 1 {
            r = mul(r, a, p);
        }
        e >>= 1;
        a = mul(a, a, p);
    }
    r
}

// Tonelli–Shanks. All moduli here come from the Eratosthenes sieve.
fn sqrt_mod(t: u32, p: u32) -> Option<u32> {
    if p == 2 || t == 0 {
        return Some(t);
    }
    if power(t, (p - 1) / 2, p) != 1 {
        return None;
    }
    let mut s = (p - 1).trailing_zeros();
    let q = (p - 1) >> s;
    let mut x = power(t, q.div_ceil(2), p);
    let mut b = power(t, q, p);
    if b == 1 {
        return Some(x);
    }
    let z = (2..p).find(|&z| power(z, (p - 1) / 2, p) == p - 1).unwrap();
    let mut c = power(z, q, p);
    while b != 1 {
        let mut i = 1;
        let mut y = mul(b, b, p);
        while y != 1 {
            i += 1;
            y = mul(y, y, p);
        }
        assert!(i < s);
        let h = power(c, 1 << (s - i - 1), p);
        x = mul(x, h, p);
        c = mul(h, h, p);
        b = mul(b, c, p);
        s = i;
    }
    Some(x)
}

#[derive(Clone, Copy)]
struct Frame {
    sign: i128,
    width: usize,
    d: i128,
    a: i128,
    b: i128,
    c: i128,
}
impl Frame {
    fn norm(self, x: i128) -> i128 {
        let z = self.d * x;
        (self.a * z + 2 * self.b) * z + self.c
    }
    fn roots(self, p: u32, root: u32) -> ([u32; 2], usize) {
        let m = i128::from(p);
        if p == 2 {
            let mut roots = [0; 2];
            let mut count = 0;
            for x in 0..2 {
                if self.norm(x) % 2 == 0 {
                    roots[count] = x as u32;
                    count += 1;
                }
            }
            return (roots, count);
        }
        let slope = (self.a * self.d).rem_euclid(m) as u32;
        if slope == 0 {
            let linear = (2 * self.b * self.d).rem_euclid(m) as u32;
            assert_ne!(linear, 0, "unsupported singular frame");
            let x = mul((-self.c).rem_euclid(m) as u32, power(linear, p - 2, p), p);
            return ([x, 0], 1);
        }
        let inv = power(slope, p - 2, p);
        let shift = (-self.b).rem_euclid(m) as u32;
        let x = mul(shift + root, inv, p);
        let y = mul(shift + p - root, inv, p);
        ([x, y], if x == y { 1 } else { 2 })
    }
}

// head[i] indexes a linked list of odd prime valuations. Each nonzero index
// names one immutable node, so extending one list cannot change another row.
fn frame_rows(frame: Frame, active: &[(u32, u32)], out: &mut impl Write) {
    let w = frame.width;
    let mut rest: Vec<u128> = (0..w)
        .map(|i| {
            let x = if frame.sign == 1 {
                i as i128
            } else {
                -1 - i as i128
            };
            frame.norm(x).unsigned_abs()
        })
        .collect();
    assert!(!rest.contains(&0));
    let mut head = vec![0usize; w];
    let mut nodes = vec![(0u32, 0usize)];
    let mut local = vec![true; w];
    for &(p, root) in active {
        let (roots, count) = frame.roots(p, root);
        let mut odd_count = 0;
        let mut last = 0;
        for &x in &roots[..count] {
            let start = if frame.sign == 1 { x } else { p - 1 - x };
            for i in (start as usize..w).step_by(p as usize) {
                let pp = u128::from(p);
                let mut v = rest[i];
                assert_eq!(v % pp, 0);
                let mut odd = false;
                loop {
                    v /= pp;
                    odd = !odd;
                    if v % pp != 0 {
                        break;
                    }
                }
                rest[i] = v;
                if odd {
                    nodes.push((p, head[i]));
                    head[i] = nodes.len() - 1;
                    odd_count += 1;
                    last = i;
                }
            }
        }
        if p as usize > w && odd_count == 1 {
            local[last] = false;
        }
    }
    for (i, r) in rest.into_iter().enumerate() {
        if r != 1 && r.isqrt().pow(2) != r {
            continue;
        }
        write!(out, "R {i} {}", u8::from(local[i])).unwrap();
        let mut link = head[i];
        while link != 0 {
            let (p, next) = nodes[link];
            write!(out, " {p}").unwrap();
            link = next;
        }
        writeln!(out).unwrap();
    }
}

fn main() {
    let primes = primes();
    let mut active = Vec::new();
    let mut out = BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines() {
        let line = line.expect("could not read frame");
        let mut f = line.split_whitespace();
        match f.next().unwrap() {
            "C" => {
                let id = f.next().unwrap();
                let n = u128::from_str_radix(id, 16).unwrap();
                let k: u128 = f.next().unwrap().parse().unwrap();
                active.clear();
                for &p in &primes {
                    let target = ((n % u128::from(p)) * (k % u128::from(p)) % u128::from(p)) as u32;
                    if let Some(root) = sqrt_mod(target, p) {
                        active.push((p, root));
                    }
                }
                writeln!(out, "C {id}").unwrap();
            }
            "H" => {
                let fields: Vec<i128> = f.map(|s| s.parse().unwrap()).collect();
                let [sign, width, d, a, b, c] = fields[..] else {
                    panic!("invalid half")
                };
                writeln!(out, "H").unwrap();
                frame_rows(
                    Frame {
                        sign,
                        width: width.try_into().unwrap(),
                        d,
                        a,
                        b,
                        c,
                    },
                    &active,
                    &mut out,
                );
            }
            "E" => writeln!(out, "E").unwrap(),
            _ => panic!("unexpected record"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashMap;

    #[test]
    fn local_odd_support_matches_direct_valuations() {
        let ps = primes();
        for (a, b, c) in [(5, 3, -14), (1, 0, -221), (7, -2, -5)] {
            for sign in [1, -1] {
                for d in [1, 2] {
                    for width in [7, 21, 41] {
                        let h = Frame {
                            sign,
                            width,
                            d,
                            a,
                            b,
                            c,
                        };
                        let discr = b * b - a * c;
                        let small: Vec<_> = ps.iter().copied().take_while(|p| *p <= 67).collect();
                        let active: Vec<_> = small
                            .iter()
                            .copied()
                            .filter_map(|p| {
                                let t = discr.rem_euclid(i128::from(p)) as u32;
                                let root = sqrt_mod(t, p);
                                assert_eq!(root.is_some(), (0..p).any(|x| mul(x, x, p) == t));
                                root.map(|r| (p, r))
                            })
                            .collect();
                        let mut output = Vec::new();
                        frame_rows(h, &active, &mut output);
                        let mut direct = Vec::new();
                        let mut counts = HashMap::new();
                        for i in 0..width {
                            let x = if sign == 1 { i as i128 } else { -1 - i as i128 };
                            let mut rest = h.norm(x).unsigned_abs();
                            let mut odd = Vec::new();
                            for &p in &small {
                                let mut parity = false;
                                while rest % u128::from(p) == 0 {
                                    parity = !parity;
                                    rest /= u128::from(p);
                                }
                                if parity {
                                    odd.push(p);
                                    *counts.entry(p).or_insert(0usize) += 1;
                                }
                            }
                            odd.reverse();
                            direct.push((rest, odd));
                        }
                        let mut expected = Vec::new();
                        for (i, (rest, odd)) in direct.into_iter().enumerate() {
                            if rest.isqrt().pow(2) == rest {
                                let local =
                                    odd.iter().all(|p| (*p as usize) <= width || counts[p] >= 2);
                                write!(expected, "R {i} {}", u8::from(local)).unwrap();
                                for p in odd {
                                    write!(expected, " {p}").unwrap();
                                }
                                writeln!(expected).unwrap();
                            }
                        }
                        assert_eq!(output, expected);
                    }
                }
            }
        }
    }
}
