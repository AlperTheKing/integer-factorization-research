//! Replay the coordinate marks of a conventional enlarged-base byte-log sieve.
//! Polynomials, roots, stopping points and prime schedule are supplied for free.
use std::hint::black_box;
use std::io::{self, Read};
use std::time::Instant;

#[derive(Clone, Copy)]
struct Entry {
    prime: usize,
    start: usize,
    weight: u8,
}

struct Half {
    width: usize,
    steps: Vec<Entry>,
    singles: Vec<(usize, u8)>,
}

fn fill(half: &Half, buf: &mut [u8]) {
    let buf = &mut buf[..half.width];
    buf.fill(0);
    for entry in &half.steps {
        let mut i = entry.start;
        while i < buf.len() {
            buf[i] = buf[i].wrapping_add(entry.weight);
            i += entry.prime;
        }
    }
    for &(i, weight) in &half.singles {
        buf[i] = buf[i].wrapping_add(weight);
    }
    black_box(buf);
}

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut halves = Vec::new();
    let mut id = "";
    let mut expected = 0;
    let mut buf = vec![0u8; 6000];
    for line in input.lines() {
        let mut fields = line.split_whitespace();
        match fields.next().unwrap() {
            "C" => {
                id = fields.next().unwrap();
                expected = fields.next().unwrap().parse::<u64>().unwrap();
                halves.clear();
            }
            "H" => halves.push(Half {
                width: fields.next().unwrap().parse().unwrap(),
                steps: vec![],
                singles: vec![],
            }),
            "P" => {
                let half = halves.last_mut().unwrap();
                let prime = fields.next().unwrap().parse::<usize>().unwrap();
                let weight = prime.ilog2() as u8;
                for v in fields {
                    let start = v.parse::<usize>().unwrap();
                    assert!(start < half.width && start < prime);
                    if start + prime >= half.width {
                        half.singles.push((start, weight));
                    } else {
                        half.steps.push(Entry {
                            prime,
                            start,
                            weight,
                        });
                    }
                }
            }
            "E" => {
                let start = Instant::now();
                for half in &halves {
                    fill(half, &mut buf);
                }
                let nanos = start.elapsed().as_nanos();
                // Outside the timed interval, repeat and verify every marked byte.
                let mut checksum = 0u64;
                for half in &halves {
                    fill(half, &mut buf);
                    checksum += buf[..half.width]
                        .iter()
                        .enumerate()
                        .map(|(i, &v)| (i as u64 + 1) * u64::from(v))
                        .sum::<u64>();
                }
                assert_eq!(checksum, expected);
                println!("{id}\t{nanos}\t{checksum}");
            }
            _ => panic!("unknown frame"),
        }
    }
}
