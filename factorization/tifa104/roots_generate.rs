//! Emit a Rust constant table using the matching upstream square-root convention.
use std::io::{self, BufWriter, Write};

extern "C" {
    fn sqrtm(a: u32, p: u32) -> u32;
    fn sqrtm_qr(a: u32, p: u32) -> u32;
}

fn main() {
    let mut offsets = Vec::new();
    let mut roots = Vec::new();
    let mut nonzero_checks = 0;
    let mut qr_checks = 0;
    for p in (3u32..=509).step_by(2) {
        if (2..).take_while(|&i| i * i <= p).any(|i| p % i == 0) {
            continue;
        }
        offsets.push(roots.len() as u16);
        let mut squares = vec![false; p as usize];
        for x in 1..=p / 2 {
            squares[((x * x) % p) as usize] = true;
        }
        roots.push(0u16); // The factor-base builder handles zero specially.
        for a in 1..p {
            let root = unsafe { sqrtm(a, p) };
            nonzero_checks += 1;
            if squares[a as usize] {
                let qr_root = unsafe { sqrtm_qr(a, p) };
                qr_checks += 1;
                assert_eq!(root, qr_root);
                assert!(root < p && root * root % p == a);
                roots.push(root as u16);
            } else {
                assert_eq!(root, u32::MAX);
                roots.push(u16::MAX);
            }
        }
    }
    assert_eq!((offsets.len(), roots.len()), (96, 22546));
    let mut out = BufWriter::new(io::stdout().lock());
    writeln!(out, "static OFFSETS: [u16; {}] = {:?};", offsets.len(), offsets).unwrap();
    writeln!(out, "static ROOTS: [u16; {}] = {:?};", roots.len(), roots).unwrap();
    out.flush().unwrap();
    eprintln!("{} table entries, {nonzero_checks} original general roots checked, {qr_checks} original QR roots checked, {} static bytes",
        roots.len(), 2 * (roots.len() + offsets.len()));
}
