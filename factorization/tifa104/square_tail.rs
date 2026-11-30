//! Strip the full native factor base at every physical position and retain square or repeated residuals.
use std::io::{self, BufRead, BufWriter, Write};

#[derive(Clone, Copy)]
struct Poly {
    sign: i128,
    width: usize,
    d: i128,
    a: i128,
    b: i128,
    c: i128,
}

impl Poly {
    fn value(&self, x: i128) -> i128 {
        let z = self.d * x;
        (self.a * z + 2 * self.b) * z + self.c
    }
    fn x(&self, i: usize) -> i128 {
        if self.sign > 0 {
            i as i128
        } else {
            -1 - i as i128
        }
    }
}

// Frame layout: C modulus multiplier prime... ; H sign width d A B C ; E.
fn power(mut value: u64, mut n: u64, p: u64) -> u64 {
    let mut z = 1;
    while n > 0 {
        if n & 1 != 0 {
            z = z * value % p;
        }
        value = value * value % p;
        n /= 2;
    }
    z
}

fn rough(poly: Poly, base: &[(u64, u64)]) -> Vec<u128> {
    let mut values = (0..poly.width)
        .map(|i| poly.value(poly.x(i)).unsigned_abs())
        .collect::<Vec<_>>();
    assert!(values.iter().all(|&v| v > 0));
    for &(p, root) in base {
        let modulo = p as i128;
        let a = (poly.d * poly.a).rem_euclid(modulo) as u64;
        let b = poly.b.rem_euclid(modulo) as u64;
        let mut roots = [0; 2];
        let count;
        if p == 2 {
            count = (0..2).filter(|&x| poly.value(x).rem_euclid(2) == 0).count();
            if count == 1 {
                roots[0] = u64::from(poly.value(0) % 2 != 0);
            }
            if count == 2 {
                roots[1] = 1;
            }
        } else if a == 0 {
            let linear = (2 * poly.b * poly.d).rem_euclid(modulo) as u64;
            assert_ne!(linear, 0);
            roots[0] = (-poly.c).rem_euclid(modulo) as u64 * power(linear, p - 2, p) % p;
            count = 1;
        } else {
            let inv = power(a, p - 2, p);
            roots[0] = ((p + root - b) % p) * inv % p;
            roots[1] = ((2 * p - root - b) % p) * inv % p;
            count = if roots[0] == roots[1] { 1 } else { 2 };
        }
        for &x in &roots[..count] {
            let residue = if poly.sign > 0 { x } else { p - 1 - x };
            for i in (residue as usize..poly.width).step_by(p as usize) {
                assert_eq!(values[i] % p as u128, 0);
                while values[i] % p as u128 == 0 {
                    values[i] /= p as u128;
                }
            }
        }
    }
    values
}

fn emit(n: u128, k: u128, primes: &[u64], polys: &[Poly], all_narrow: bool, out: &mut impl Write) {
    let base = primes
        .iter()
        .map(|&p| {
            let target = ((n % p as u128) * (k % p as u128) % p as u128) as u64;
            let root = (0..p)
                .find(|x| x * x % p == target)
                .expect("factor-base root");
            (p, root)
        })
        .collect::<Vec<_>>();
    let mut residuals = Vec::new();
    let mut offsets = Vec::new();
    for poly in polys {
        offsets.push(residuals.len());
        residuals.extend(rough(*poly, &base));
    }
    assert!(residuals.len() < u32::MAX as usize);
    let mut indices: Vec<u32> = (0..residuals.len() as u32).collect();
    indices.sort_unstable_by_key(|&i| residuals[i as usize]);
    let mut keep = vec![false; residuals.len()];
    let mut prev = 0;
    while prev < indices.len() {
        let r = residuals[indices[prev] as usize];
        let mut end = prev + 1;
        while end < indices.len() && residuals[indices[end] as usize] == r {
            end += 1;
        }
        let root = r.isqrt();
        if end - prev >= 2 || root * root == r {
            for &id in &indices[prev..end] {
                keep[id as usize] = true;
            }
        }
        prev = end;
    }
    writeln!(out, "C {n:x} {}", residuals.len()).unwrap();
    for (part, (&offset, poly)) in offsets.iter().zip(polys).enumerate() {
        for i in 0..poly.width {
            if (all_narrow && n.ilog2() < 80) || keep[offset + i] {
                let r = residuals[offset + i];
                writeln!(out, "R {} {i} {r:x}", part + 1).unwrap();
            }
        }
    }
}

fn main() {
    let mut out = BufWriter::new(io::stdout().lock());
    let args: Vec<_> = std::env::args().skip(1).collect();
    assert!(args.is_empty() || args == ["--all-narrow"]);
    let mut n = 0;
    let mut k = 0;
    let mut primes = Vec::new();
    let mut polys = Vec::new();
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut fields = line.split_whitespace();
        match fields.next().unwrap() {
            "C" => {
                n = u128::from_str_radix(fields.next().unwrap(), 16).unwrap();
                k = fields.next().unwrap().parse().unwrap();
                primes = fields.map(|p| p.parse().unwrap()).collect();
                polys.clear();
            }
            "H" => {
                let v = fields
                    .map(|p| p.parse::<i128>().unwrap())
                    .collect::<Vec<_>>();
                assert_eq!(v.len(), 6);
                polys.push(Poly {
                    sign: v[0],
                    width: v[1] as usize,
                    d: v[2],
                    a: v[3],
                    b: v[4],
                    c: v[5],
                });
            }
            "E" => emit(n, k, &primes, &polys, !args.is_empty(), &mut out),
            _ => panic!("unknown input"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn direct_stripping_matches_all_roots() {
        // With A=3, B=1, the prime 3 divides A and 2 can divide every doubled value.
        for d in [1, 2] {
            for sign in [-1, 1] {
                let poly = Poly {
                    sign,
                    width: 45,
                    d,
                    a: 3,
                    b: 1,
                    c: -40,
                }; // discriminant 121
                let ps = [2, 3, 5, 7, 11, 13, 17, 19];
                let base = ps.iter().map(|&p| (p, 11 % p)).collect::<Vec<_>>();
                // This polynomial has two exact integer roots in ordinary indexing. Move
                // to a nonsquare discriminant with the same roots modulo these primes.
                let product: i128 = ps.into_iter().map(i128::from).product();
                let poly = Poly {
                    c: poly.c - product,
                    ..poly
                };
                let mut expected = Vec::new();
                for i in 0..poly.width {
                    let mut v = poly.value(poly.x(i)).unsigned_abs();
                    assert_ne!(v, 0);
                    for &p in &ps {
                        while v % u128::from(p) == 0 {
                            v /= u128::from(p);
                        }
                    }
                    expected.push(v);
                }
                assert_eq!(expected, rough(poly, &base));
            }
        }
    }
}
