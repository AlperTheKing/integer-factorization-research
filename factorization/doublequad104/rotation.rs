//! Frozen scalar sieve over integer slopes in a two-quadratic pencil.
#![forbid(unsafe_code)]

use std::collections::BTreeMap;
use std::io::{self, BufRead};

type Form = [i128; 3]; // C, B, A
const STRIDE: i128 = 2048;
const PRIMES: [i128; 8] = [3, 5, 11, 13, 17, 19, 23, 31];

fn gcd(mut a: i128, mut b: i128) -> i128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a.abs()
}

fn dot(f: Form, g: Form) -> i128 {
    f.into_iter().zip(g).map(|(a, b)| a * b).sum()
}

fn orient(f: Form) -> Form {
    if f.into_iter().rev().find(|v| *v != 0).unwrap() < 0 {
        f.map(|v| -v)
    } else {
        f
    }
}

fn basis(n: i128) -> (i128, Form, Form) {
    let root = n.isqrt();
    let m = root + i128::from(n - root * root > root);
    let (mut f, mut g) = ([-m, 1, 0], [n - m * m, 0, 1]);
    loop {
        if dot(f, f) > dot(g, g) {
            std::mem::swap(&mut f, &mut g);
        }
        let norm = dot(f, f);
        let pair = dot(f, g);
        if 2 * pair.abs() <= norm {
            break;
        }
        let nearest = pair.signum() * ((2 * pair.abs() + norm) / (2 * norm));
        g = std::array::from_fn(|i| g[i] - nearest * f[i]);
    }
    (m, orient(f), orient(g))
}

fn disc([c, b, a]: Form) -> i128 {
    b * b - 4 * a * c
}

fn mixed([c, b, a]: Form, [w, v, u]: Form) -> i128 {
    2 * b * v - 4 * (a * w + c * u)
}

fn rationally_reducible(d: i128) -> bool {
    d >= 0 && d.isqrt().pow(2) == d
}

fn exact_y(d: i128, h: i128) -> Option<i128> {
    if d == 0 || h == 0 || d.signum() != h.signum() {
        return None;
    }
    let shared = gcd(d, h);
    let x = d.abs() / shared;
    let z = h.abs() / shared;
    let a = x.isqrt();
    let b = z.isqrt();
    (a * a == x && b * b == z).then(|| shared * a * b)
}

fn square_masks() -> [u32; 8] {
    PRIMES.map(|p| (0..p).fold(0, |mask, x| mask | 1u32 << (x * x % p)))
}

fn check_coefficients(f: Form, g: Form) -> Result<(), String> {
    if f.into_iter().chain(g).any(|v| v.abs() > 1i128 << 50) {
        return Err("coefficient outside the i128 arithmetic domain".into());
    }
    Ok(())
}

fn rotation(f: Form, g: Form, t: i128) -> Form {
    std::array::from_fn(|i| f[i] + t * g[i])
}

fn resultant_factors(j: i128, y: i128) -> [i128; 2] {
    let half = j / 2;
    assert_eq!(j % 2, 0);
    assert_eq!((half - y) % 2, 0);
    [(half - y) / 2, (half + y) / 2]
}

fn factor(n: i128, j: i128, y: i128) -> Option<i128> {
    resultant_factors(j, y)
        .into_iter()
        .map(|x| gcd(n, x))
        .find(|v| 1 < *v && *v < n)
        .map(|v| v.min(n / v))
}

#[derive(Default)]
struct Counts {
    slopes: usize,
    degenerate: usize,
    wrong_sign: usize,
    survivors: usize,
    equal: usize,
    split: usize,
    factor: i128,
}

fn inspect(n: i128, f: Form, g: Form, radius: i128) -> Result<Counts, String> {
    check_coefficients(f, g)?;
    let base = disc(f);
    if f[2] == 0 || rationally_reducible(base) {
        return Err("the base is linear or reducible".into());
    }
    let masks = square_masks();
    let mut out = Counts::default();
    for t in -radius..=radius {
        if t == 0 {
            continue;
        }
        out.slopes += 1;
        let h = rotation(f, g, t);
        let d = disc(h);
        if h[2] == 0 || rationally_reducible(d) {
            out.degenerate += 1;
            continue;
        }
        if base.signum() != d.signum() {
            out.wrong_sign += 1;
            continue;
        }
        if !PRIMES.iter().zip(masks).all(|(&p, mask)| {
            let residue = base.rem_euclid(p) * d.rem_euclid(p) % p;
            (mask >> residue) & 1 != 0
        }) {
            continue;
        }
        out.survivors += 1;
        if let Some(y) = exact_y(base, d) {
            out.equal += 1;
            if let Some(v) = factor(n, mixed(f, h), y) {
                out.split += 1;
                out.factor = out.factor.max(v);
            }
        }
    }
    Ok(out)
}

fn signature(d: i128, masks: &[u32; 8]) -> u32 {
    let size = d.abs();
    let twos = size.trailing_zeros();
    let odd = size >> twos;
    let mut key = (u32::from(d < 0) << 3) | ((twos & 1) << 2) | ((odd % 8) as u32 >> 1);
    for (&p, mask) in PRIMES.iter().zip(masks) {
        let mut u = size;
        let mut parity = 0;
        while u % p == 0 {
            u /= p;
            parity ^= 1;
        }
        let square = (mask >> (u % p)) & 1;
        key = (key << 2) | (parity << 1) | square;
    }
    key
}

#[derive(Default)]
struct PairCounts {
    eligible: usize,
    survivors: usize,
    equal: usize,
    split: usize,
    factor: i128,
    small_heights: bool,
}

fn pairs(n: i128, f: Form, g: Form, radius: i128, use_key: bool) -> Result<PairCounts, String> {
    check_coefficients(f, g)?;
    let masks = square_masks();
    let mut groups = BTreeMap::<u32, Vec<(i128, Form)>>::new();
    let mut out = PairCounts::default();
    let max_height_sq = [-radius, radius].map(|t| {
        let h = rotation(f, g, t);
        dot(h, h)
    });
    out.small_heights = 2 * max_height_sq.into_iter().max().unwrap() < n;
    for t in -radius..=radius {
        let h = rotation(f, g, t);
        let d = disc(h);
        if h[2] == 0 || rationally_reducible(d) {
            continue;
        }
        out.eligible += 1;
        let key = if use_key { signature(d, &masks) } else { 0 };
        let bucket = groups.entry(key).or_default();
        for &(other_d, other_h) in bucket.iter() {
            out.survivors += 1;
            if let Some(y) = exact_y(d, other_d) {
                out.equal += 1;
                if let Some(v) = factor(n, mixed(h, other_h), y) {
                    out.factor = out.factor.max(v);
                    out.split += 1;
                }
            }
        }
        bucket.push((d, h));
    }
    Ok(out)
}

fn main() -> Result<(), String> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args.as_slice() == ["--witness"] {
        let n = 143;
        let f = [1, 4, 1];
        let g = [-5, -4, 2];
        let h = std::array::from_fn(|i| f[i] + g[i]);
        let y = exact_y(disc(f), disc(h)).unwrap();
        let j = mixed(f, h);
        assert_eq!(resultant_factors(j, y), [-11, 13]);
        assert_eq!(resultant_factors(j, y).map(|x| gcd(n, x)), [11, 13]);
        let odd_f = [-1, 1, 1];
        let odd_h = [1, 3, 1];
        let odd_y = exact_y(disc(odd_f), disc(odd_h)).unwrap();
        assert_eq!(resultant_factors(mixed(odd_f, odd_h), odd_y), [-1, 4]);
        let out = inspect(n, f, g, 1)?;
        assert_eq!((out.equal, out.split, out.factor), (1, 1, 11));
        for (n, f, g) in [(143, f, g), (85, [-4, -6, 3], [1, 0, 1])] {
            let tested = pairs(n, f, g, 64, true)?;
            let brute = pairs(n, f, g, 64, false)?;
            assert_eq!(
                (tested.equal, tested.split, tested.factor),
                (brute.equal, brute.split, brute.factor)
            );
            assert!(tested.equal > 0);
            if n == 143 {
                assert_eq!(tested.factor, 11);
            }
        }
        println!("n=143 t=1 y={y} J={j} gcds=11,13");
        return Ok(());
    }
    let all_pairs = args.as_slice() == ["--pairs"];
    if !args.is_empty() && !all_pairs {
        return Err(
            "usage: rotation [--witness|--pairs], otherwise decimal N per input line".into(),
        );
    }
    if all_pairs {
        println!(
            "n\tbits\teligible_slopes\tall_pairs\tkey_survivors\tequal_pairs\tsplit_pairs\tfactor\tall_heights_force_split"
        );
    } else {
        println!(
            "n\tbits\tslopes\tdegenerate\twrong_sign\tscreen_survivors\tequal_fields\tsplit_slopes\tfactor"
        );
    }
    for line in io::stdin().lock().lines() {
        let line = line.map_err(|e| e.to_string())?;
        let n: i128 = line.trim().parse::<i128>().map_err(|e| e.to_string())?;
        if !(3..(1i128 << 104)).contains(&n) || n % 2 == 0 {
            return Err("expected an odd integer below 2^104".into());
        }
        let (_m, f, g) = basis(n);
        let bits = n.ilog2() + 1;
        if all_pairs {
            let c = pairs(n, f, g, STRIDE, true)?;
            let count = c.eligible * c.eligible.saturating_sub(1) / 2;
            println!(
                "{n}\t{bits}\t{}\t{count}\t{}\t{}\t{}\t{}\t{}",
                c.eligible,
                c.survivors,
                c.equal,
                c.split,
                c.factor,
                u8::from(c.small_heights)
            );
            continue;
        }
        let c = inspect(n, f, g, STRIDE)?;
        println!(
            "{n}\t{bits}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            c.slopes, c.degenerate, c.wrong_sign, c.survivors, c.equal, c.split, c.factor
        );
    }
    Ok(())
}
