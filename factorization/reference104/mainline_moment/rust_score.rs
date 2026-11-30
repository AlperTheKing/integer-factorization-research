//! Frozen signed quarter-moment ranking for mainline SIQS in the 132–192-bit domain.
use std::cmp::Ordering;
use std::slice;

struct PrimeBits { p: u32, square: [u64; 8] }
include!(env!("RUST_SCORE_TABLE"));

fn jacobi(mut a: u32, mut p: u32) -> i8 {
    let mut sign = 1;
    while a != 0 {
        let twos = a.trailing_zeros();
        a >>= twos;
        if twos & 1 != 0 && matches!(p & 7, 3 | 5) { sign = -sign; }
        if a & p & 3 == 3 { sign = -sign; }
        (a, p) = (p % a, a);
    }
    if p == 1 { sign } else { 0 }
}

fn squarefree(n: u32) -> bool {
    let mut d = 2;
    while d*d <= n {
        if n % (d*d) == 0 { return false; }
        d += 1;
    }
    true
}

fn candidates(bits: u32, nmod8: u32) -> Vec<Candidate> {
    let odd = if bits >= 167 { 511 } else { 255 };
    let even = if bits >= 145 { 26 } else { 0 };
    let mut ks = vec![1i32, 2];
    for k in (3..=odd).step_by(2).chain((6..=even).step_by(2)) {
        if squarefree(k) { ks.push(k as i32); }
    }
    let count = ks.len();
    for i in 0..count { ks.push(-ks[i]); }
    let z = 1.1892071150027210667_f64;
    ks.into_iter().map(|k| {
        let residue = nmod8.wrapping_mul(k as u32) & 7;
        let credit = match residue {
            1 => z*z/(2.0-z),
            5 => 0.5*(1.0+z*z),
            _ => 0.5*(1.0+z),
        };
        let mut base = -0.5 * (k.unsigned_abs() as f64).ln() + 4.0 * credit.ln();
        if k < 0 { base -= 1.2080321333; }
        Candidate { k, base, score: base, accepted: 0, next: 0 }
    }).collect()
}

struct Candidate { k: i32, base: f64, score: f64, accepted: u32, next: usize }
struct Prime { p: u32, n_symbol: i8, split: f64, ramified: f64 }

struct Evidence<'a> { n: &'a [u32], primes: Vec<Prime> }
impl Evidence<'_> {
    fn get(&mut self, index: usize) -> &Prime {
        if index == self.primes.len() {
            let p = if index < SMALL.len() { SMALL[index].p } else {
                let mut next = self.primes[index-1].p.checked_add(2).expect("prime index overflow");
                while self.primes.iter().take_while(|v| v.p <= next/v.p).any(|v| next % v.p == 0) {
                    next = next.checked_add(2).expect("prime index overflow");
                }
                next
            };
            let rem = self.n.iter().rev().fold(0u64, |r, &word| ((r << 32) | word as u64) % p as u64);
            let z = (p as f64).sqrt().sqrt();
            self.primes.push(Prime {
                p, n_symbol: jacobi(rem as u32,p),
                ramified: 4.0*((z-1.0)/p as f64).ln_1p(),
                split: 4.0*(2.0*(z-1.0)/(p as f64-z)).ln_1p(),
            });
        }
        &self.primes[index]
    }
}

impl Candidate {
    fn advance(&mut self, stream: &mut Evidence, wanted: u32) {
        if self.accepted > wanted {
            self.score = self.base;
            self.accepted = 0;
            self.next = 0;
        }
        let mag = self.k.unsigned_abs();
        while self.accepted < wanted {
            let index = self.next;
            self.next += 1;
            let prime = stream.get(index);
            if mag >= prime.p && mag % prime.p == 0 {
                self.score += prime.ramified;
            } else {
                if prime.n_symbol == 0 { continue; }
                let chi = if let Some(bits) = SMALL.get(index) {
                    if bits.square[(mag/64) as usize] >> (mag%64) & 1 != 0 { 1 } else { -1 }
                } else {
                    jacobi(mag % prime.p, prime.p)
                };
                let target = if self.k < 0 && prime.p & 3 == 3 { -prime.n_symbol } else { prime.n_symbol };
                if chi != target { continue; }
                self.score += prime.split;
            }
            self.accepted += 1;
        }
    }
}

fn rank(active: &mut [usize], candidates: &[Candidate]) {
    active.sort_unstable_by(|&a,&b| {
        let order = candidates[b].score.partial_cmp(&candidates[a].score).expect("finite local scores");
        if order == Ordering::Equal { a.cmp(&b) } else { order }
    });
}

fn choose(n: &[u32], bits: u32, fb: u32, refine: u32) -> i32 {
    let mut candidates = candidates(bits,n[0] & 7);
    let mut active: Vec<usize> = (0..candidates.len()).collect();
    let mut stream = Evidence { n, primes: Vec::new() };
    let mut stage = |active: &mut [usize], depth: u32| {
        for &index in active.iter() { candidates[index].advance(&mut stream,depth); }
        rank(active,&candidates);
        candidates[active[0]].k
    };
    if bits < 145 {
        let depth = (fb/20).max(1).min(fb);
        let first = stage(&mut active,depth);
        if refine == 0 { return first; }
        let next = (fb/refine).max(1).min(fb);
        if next <= depth { return first; }
        active.truncate(5);
        return stage(&mut active,next);
    }
    let first = (fb/40).clamp(32,64).min(fb);
    let second = (fb/12).clamp(128,512).min(fb);
    let last = (fb/3).clamp(1,2000).min(fb);
    stage(&mut active,first);
    active.truncate(if bits >= 167 { 12 } else { 8 });
    stage(&mut active,second);
    let cutoff = candidates[active[2]].score - 0.05;
    let keep = active.iter().skip(3).take_while(|&&i| candidates[i].score >= cutoff).count()+3;
    active.truncate(keep);
    for &i in &active { candidates[i].advance(&mut stream,last); }
    rank(&mut active,&candidates);
    candidates[active[0]].k
}

/// Modulus words are unsigned, little-endian by significance. FB sizes are chosen by native SIQS.
#[no_mangle]
pub unsafe extern "C" fn rust_quarter_rank(ptr: *const u32, len: usize, fb: u32, refine: u32) -> i32 {
    if ptr.is_null() || !(5..=6).contains(&len) || fb == 0 { return 0; }
    let n = slice::from_raw_parts(ptr,len);
    let bits = len as u32*32 - n[len-1].leading_zeros();
    if !(132..=192).contains(&bits) || n[0]&1 == 0 || n[len-1]==0 { return 0; }
    let k = choose(n,bits,fb,refine);
    #[cfg(score_audit)]
    eprintln!("RUST_SCORE {bits} {fb} {refine} {k}");
    k
}
