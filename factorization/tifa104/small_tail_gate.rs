//! Retrospective gate replay. Reads bounded SIQS C/H/E frames, emits the native
//! credited sum and local-norm gate mask for each physical position in order.
use std::io::{self, BufRead, BufWriter, Write};

fn replay<W: Write>(out: &mut W, k: u32, base: &[u32], half: &[i128]) -> io::Result<()> {
    let [sign, width, d, a, b, c] = <[i128; 6]>::try_from(half).unwrap();
    let width = usize::try_from(width).unwrap();
    let norms: Vec<u128> = (0..width).map(|i| {
        let x = if sign > 0 { i as i128 } else { -1 - i as i128 };
        let z = d * x;
        ((a * z + 2 * b) * z + c).unsigned_abs()
    }).collect();
    let mut native = vec![0u32; width];
    let mut omitted = vec![[1u128; 3]; width];
    // On these 80-bit frames the native approximer lower index never exceeds
    // the first index in a. Independently verify the resulting score cuts.
    assert!(base.len() < 150);
    let first_a = base.iter().position(|p| a % i128::from(*p) == 0).unwrap();
    let skip = 10.min(first_a + 1);
    let mut visits = [0usize; 3];
    for (j, &p) in base.iter().enumerate() {
        let q = i128::from(p);
        let excluded = j < skip || a % q == 0;
        let lg = p.ilog2();
        let weight = if k % p == 0 { 2 * ((lg + 1) / 2) } else {
            lg + u32::from(u64::from(p).pow(2) >= (2u64 << (2 * lg)))
        };
        // Brute roots remove dependence on the native square-root routines.
        for root in 0..p {
            let z = d * i128::from(root);
            if ((a * z + 2 * b) * z + c) % q != 0 { continue; }
            let first = if sign > 0 { root } else { p - 1 - root };
            for i in (first as usize..width).step_by(p as usize) {
                if !excluded { native[i] += weight; continue; }
                let p = u128::from(p);
                let mut v = norms[i] / p;
                assert_ne!(v, 0);
                omitted[i][0] *= p;
                omitted[i][1] *= p;
                omitted[i][2] *= p;
                visits[0] += 1;
                let mut exponent = 1;
                while v % p == 0 {
                    v /= p;
                    exponent += 1;
                    if exponent <= 2 { omitted[i][1] *= p; }
                    omitted[i][2] *= p;
                    if exponent == 2 { visits[1] += 1; }
                    visits[2] += 1;
                }
            }
        }
    }
    writeln!(out, "H {} {} {}", visits[0], visits[1], visits[2])?;
    for i in 0..width {
        let f = norms[i];
        let score = native[i];
        let mut mask = 0u32;
        let mut j = 0;
        for small in [1, omitted[i][0], omitted[i][1], omitted[i][2]] {
            for slack in [-4i32, -2, 0, 2, 4] {
                let shift = (score as i32 + 28 + slack) as u32;
                if small << shift >= f { mask |= 1 << j; }
                j += 1;
            }
        }
        writeln!(out, "{} {:x}", score, mask)?;
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let stdin = io::stdin();
    let mut out = BufWriter::new(io::stdout().lock());
    let mut k = 0u32;
    let mut base = Vec::new();
    let mut active = false;
    for line in stdin.lock().lines() {
        let line = line?;
        let mut fields = line.split_ascii_whitespace();
        match fields.next().unwrap() {
            "C" => {
                let n = fields.next().unwrap();
                let modulus = u128::from_str_radix(n, 16).unwrap();
                active = modulus.ilog2() == 79;
                if active {
                    k = fields.next().unwrap().parse().unwrap();
                    base = fields.map(|p| p.parse::<u32>().unwrap()).collect();
                    writeln!(out, "C {n}")?;
                }
            }
            "H" if active => {
                let half: Vec<i128> = fields.map(|v| v.parse().unwrap()).collect();
                replay(&mut out, k, &base, &half)?;
            }
            "E" | "H" => (),
            other => panic!("invalid frame {other}"),
        }
    }
    out.flush()
}
