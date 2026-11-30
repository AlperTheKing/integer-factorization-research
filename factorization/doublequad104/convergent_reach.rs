//! Labeled coverage of unimodular companions, using exact complete quotients.
#![forbid(unsafe_code)]
use std::io::{self, BufRead};

const HORIZONS: [u32; 6] = [1, 16, 256, 4096, 65_536, 1_048_576];

struct Reach {
    first: u32,
    smaller: u32,
    norm: i128,
    offset: u128,
    period: u32,
}

fn reach(n: u128, p: u128, q: u128, limit: u32) -> Reach {
    assert!(2 < p && p < q && q <= 4 * p && p * q == n && n < 1 << 105);
    let radicand = 4 * n;
    let base = radicand.isqrt();
    assert!(base * base < radicand);
    let sum = p + q;
    let mut offset = 0;
    let mut denominator = 1;
    let mut digit = base;
    let mut result = Reach {
        first: 0,
        smaller: 0,
        norm: 0,
        offset: 0,
        period: 0,
    };
    for index in 1..=limit {
        offset = digit * denominator - offset;
        denominator = (radicand - offset * offset) / denominator;
        digit = (base + offset) / denominator;
        // The signed norm and mixed product with the preceding convergent have
        // alternating signs. Both determinant orientations are available.
        if (sum - offset) % denominator == 0 || (sum + offset) % denominator == 0 {
            let negative_norm = index % 2 == 1;
            let eligible = negative_norm || denominator.isqrt().pow(2) != denominator;
            if eligible {
                if result.first == 0 {
                    result.first = index;
                    result.norm = if negative_norm {
                        -(denominator as i128)
                    } else {
                        denominator as i128
                    };
                    result.offset = offset;
                }
                if result.smaller == 0 && denominator <= q - p {
                    result.smaller = index;
                }
            }
        }
        // For sqrt(4N), a norm of -1 is impossible modulo 4. A complete
        // period therefore returns both the state and the norm sign.
        if denominator == 1 && offset == base {
            assert_eq!(index % 2, 0);
            result.period = index;
            break;
        }
    }
    result
}

fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let limit = match args.as_slice() {
        [] => HORIZONS[5],
        [flag, steps] if flag == "--steps" => steps.parse::<u32>().expect("positive step count"),
        _ => panic!("usage: convergent-reach [--steps N] < certified-manifest.tsv"),
    };
    assert!(limit > 0);
    let mut lines = io::stdin().lock().lines().map(|s| s.expect("input line"));
    assert_eq!(
        lines.next().as_deref(),
        Some("seed\tid\tbits\tn_hex\tp_hex\tq_hex")
    );
    println!(
        "seed\tid\tbits\tn_hex\tfirst_index\tnorm\toffset\tfirst_smaller_index\tperiod_within_limit"
    );
    for line in lines {
        let fields: Vec<_> = line.split('\t').collect();
        assert_eq!(fields.len(), 6);
        let from_hex = |i: usize| u128::from_str_radix(fields[i], 16).expect("hex value");
        let result = reach(from_hex(3), from_hex(4), from_hex(5), limit);
        println!(
            "{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            fields[0],
            fields[1],
            fields[2],
            fields[3],
            result.first,
            result.norm,
            result.offset,
            result.smaller,
            result.period
        );
    }
}
