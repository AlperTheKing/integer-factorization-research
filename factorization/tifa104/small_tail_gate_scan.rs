//! Paid scalar scan: omitted odd-prime power marks, quadratic recurrence,
//! 2-adic valuations, local comparison, and writing candidate indices.
use std::hint::black_box;
use std::io::{self, BufRead};
use std::time::Instant;

struct Half {
    width: usize,
    first: i64,
    delta: i64,
    second: i64,
    scores: Vec<u8>,
    marks: Vec<(usize, usize, u64)>,
}

fn scan(halves: &[Half], odd: &mut [u64], hits: &mut Vec<u32>) {
    hits.clear();
    let mut offset = 0;
    for half in halves {
        let odd = &mut odd[..half.width];
        odd.fill(1);
        for &(first, step, prime) in &half.marks {
            let mut i = first;
            while i < odd.len() {
                odd[i] *= prime;
                i += step;
            }
        }
        let mut val = half.first;
        let mut delta = half.delta;
        for (i, (&small,&score)) in odd.iter().zip(&half.scores).enumerate() {
            let f = val.unsigned_abs();
            let bit = (u32::from(score) + f.trailing_zeros() + 28).min(63);
            if (f-1) >> bit < small {
                hits.push(offset+i as u32);
            }
            val += delta;
            delta += half.second;
        }
        offset += half.width as u32;
    }
    black_box(hits);
}

fn checksum(hits: &[u32]) -> u64 {
    hits.iter().enumerate().map(|(i,&j)| (i as u64+1)*(u64::from(j)+1)).sum()
}

fn main() {
    let mut id = String::new();
    let mut halves: Vec<Half> = Vec::new();
    let mut odd = vec![0u64; 6000];
    let mut hits = Vec::with_capacity(10000);
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut fields = line.split_ascii_whitespace();
        match fields.next().unwrap() {
            "C" => { id = fields.next().unwrap().to_owned(); halves.clear(); }
            "H" => halves.push(Half {
                width: fields.next().unwrap().parse().unwrap(),
                first: fields.next().unwrap().parse().unwrap(),
                delta: fields.next().unwrap().parse().unwrap(),
                second: fields.next().unwrap().parse().unwrap(),
                scores: vec![], marks: vec![],
            }),
            "S" => {
                let s = fields.next().unwrap().as_bytes();
                let h = halves.last_mut().unwrap();
                assert_eq!(s.len(), 2*h.width);
                h.scores = s.chunks_exact(2).map(|c| u8::from_str_radix(std::str::from_utf8(c).unwrap(),16).unwrap()).collect();
            }
            "P" => {
                let h = halves.last_mut().unwrap();
                let first:usize = fields.next().unwrap().parse().unwrap();
                let step:usize = fields.next().unwrap().parse().unwrap();
                let prime = fields.next().unwrap().parse().unwrap();
                assert!(first<h.width && step>0);
                h.marks.push((first,step,prime));
            }
            "E" => {
                let wanted:usize = fields.next().unwrap().parse().unwrap();
                let expected:u64 = fields.next().unwrap().parse().unwrap();
                let start = Instant::now();
                scan(black_box(&halves),&mut odd,&mut hits);
                let ns = start.elapsed().as_nanos();
                assert_eq!((hits.len(),checksum(&hits)),(wanted,expected));
                println!("{id} {ns} {wanted}");
            }
            _ => panic!("unknown record"),
        }
    }
}
