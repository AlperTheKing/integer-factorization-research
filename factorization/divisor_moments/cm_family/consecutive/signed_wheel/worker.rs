use std::{
    env, fs,
    io::{self, BufRead, Write},
};
unsafe extern "C" {
    fn getfactor_uecm_edw(n: u64, arbitrary: i32, state: *mut u64) -> u64;
    fn a4pair_verdict(hi: u64, lo: u64) -> i32;
}
fn seed(n: u64) -> u64 {
    let mut z = n.wrapping_add(0x9e3779b97f4a7c15);
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}
fn main() {
    let args: Vec<_> = env::args().collect();
    let panels: Vec<Vec<u64>> = args[1..]
        .iter()
        .map(|path| {
            fs::read_to_string(path)
                .unwrap()
                .lines()
                .skip(1)
                .map(|r| r.split_once('\t').unwrap().1.parse().unwrap())
                .collect()
        })
        .collect();
    let out = io::stdout();
    let mut lock = out.lock();
    writeln!(lock, "ready").unwrap();
    lock.flush().unwrap();
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let args: Vec<usize> = line
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        let (panel, offset, workers, repeats) = (args[0], args[1], args[2], args[3]);
        let ns = &panels[panel];
        let mut hash = 0u64;
        for r in 0..repeats {
            // Rotate by an even stride to retain the same worker assignment.
            for i in (offset..ns.len()).step_by(workers) {
                let n = ns[(i + 38 * r) % ns.len()];
                let mut state = seed(n);
                let f = unsafe { getfactor_uecm_edw(n, 1, &mut state) };
                assert!(f > 1 && f < n && n % f == 0);
                let g = n / f;
                let (p, q) = (f.min(g), f.max(g));
                for v in [p, q] {
                    assert!(matches!(unsafe { a4pair_verdict(0, v) }, 1 | 2));
                    hash = hash.rotate_left(9) ^ v;
                }
            }
        }
        writeln!(lock, "{hash}").unwrap();
        lock.flush().unwrap();
    }
}
