// Invoked by run.py after it verifies the fixed capture. Each complete
// factorization refers to X² - kN = 2A Q(pos-M).
use std::collections::HashMap;
use std::fmt::Write as _;
use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter, Write};

#[repr(C)]
#[derive(Copy, Clone, Default)]
struct PrimePower { hi: u64, lo: u64, exp: u64 }
extern "C" { fn exterior(hi: u64, lo: u64, out: *mut PrimePower) -> usize; }

struct Divisor { p: u64, inv: u128, bound: u128, word_bound: u64 }
impl Divisor {
    fn new(p: u64) -> Self {
        assert!(p > 2 && p % 2 == 1);
        let mut inv = 1u128;
        for _ in 0..7 {
            inv = inv.wrapping_mul(2u128.wrapping_sub(inv.wrapping_mul(p as u128)));
        }
        Self { p, inv, bound: u128::MAX / p as u128, word_bound: u64::MAX / p }
    }
}
type Powers = Vec<(u128, u32)>;

// For odd p, q = n*p⁻¹ mod 2^w is the exact quotient iff q <= floor((2^w-1)/p).
// Change word width once the remaining cofactor fits. This affects replay cost only.
fn strip_fb(mut n: u128, base: &[Divisor], factors: &mut Powers) -> u128 {
    assert!(n != 0);
    let twos = n.trailing_zeros();
    if twos != 0 { factors.push((2, twos)); n >>= twos; }
    let mut i = 0;
    while n > u64::MAX as u128 && i < base.len() {
        let d = &base[i];
        let mut e = 0;
        loop {
            let q = n.wrapping_mul(d.inv);
            if q > d.bound { break; }
            n = q;
            e += 1;
        }
        if e != 0 { factors.push((d.p as u128, e)); }
        i += 1;
    }
    if n > u64::MAX as u128 { return n; }
    let mut word = n as u64;
    for d in &base[i..] {
        if word < d.p { break; }
        let mut e = 0;
        loop {
            let q = word.wrapping_mul(d.inv as u64);
            if q > d.word_bound { break; }
            word = q;
            e += 1;
        }
        if e != 0 { factors.push((d.p as u128, e)); }
    }
    word as u128
}

fn describe(f: &[(u128,u32)], s: &mut String) {
    if f.is_empty() { s.push('-'); return; }
    for (i, &(p, e)) in f.iter().enumerate() {
        if i > 0 { s.push(','); }
        write!(s,"{p}").unwrap();
        if e != 1 { write!(s,"^{e}").unwrap(); }
    }
}
fn read(path: &str) -> io::Lines<BufReader<File>> {
    BufReader::new(File::open(path).unwrap()).lines()
}
fn main() -> io::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    let idx: usize = args[1].parse().unwrap();
    assert!(idx < 8);
    let mut base = Vec::new();
    for l in read(&args[2]).skip(1) {
        let line = l?;
        let mut cols = line.split('\t');
        if cols.next().unwrap().parse::<usize>().unwrap() != idx { continue; }
        let i: usize = cols.next().unwrap().parse().unwrap();
        let p: u64 = cols.next().unwrap().parse().unwrap();
        match i { 0 => assert_eq!(p,0), 1 => assert_eq!(p,2), _ => {
            assert_eq!(base.len()+2,i);
            base.push(Divisor::new(p));
        }}
    }
    assert_eq!(base.len(),5198);
    assert!(base.windows(2).all(|w| w[0].p < w[1].p));
    let mut result = BufWriter::new(io::stdout().lock());
    writeln!(result,"ordinal\tpos\tx\tnegative\tbase\tresidual\texterior\tstored")?;
    let mut last_a = 0;
    let mut a_powers = Powers::new();
    let mut powers = Powers::new();
    let mut merged = Powers::new();
    let mut output = String::new();
    let mut ext = Powers::new();
    for (ord, line) in read(&args[3]).skip(1).enumerate() {
        let line = line?;
        let cols: Vec<_> = line.split('\t').collect();
        assert_eq!(cols[0].parse::<usize>().unwrap(),ord);
        let a: i128 = cols[3].parse().unwrap();
        let b: i128 = cols[4].parse().unwrap();
        let c: i128 = cols[5].parse().unwrap();
        if a != last_a {
            a_powers.clear();
            assert_eq!(strip_fb((2*a) as u128,&base,&mut a_powers),1);
            last_a = a;
        }
        let stored: HashMap<i128,u128> = cols[10].split(',').filter(|&s| s!="-").map(|s| {
            let mut values = s.split(':').map(|v| v.parse::<u128>().unwrap());
            (values.next().unwrap() as i128, values.next().unwrap()*values.next().unwrap())
        }).collect();
        for entry in cols[6].split(',').filter(|&s| s!="-") {
            let pos: i128 = entry.parse().unwrap();
            let t = pos-30720;
            let x = (2*a*t + b).unsigned_abs();
            let q = (2*a*t + 2*b)*t + c;
            powers.clear();
            let r = strip_fb(q.unsigned_abs(),&base,&mut powers);
            let mut words = [PrimePower::default();32];
            let count = unsafe { exterior((r >> 64) as u64,r as u64,words.as_mut_ptr()) };
            ext.clear();
            for p in &words[..count] {
                ext.push((((p.hi as u128) << 64) | p.lo as u128, p.exp.try_into().unwrap()));
            }
            ext.sort_unstable();
            assert_eq!(ext.iter().map(|&(p,e)| p.pow(e)).product::<u128>(),r);
            assert_eq!(powers.iter().map(|&(p,e)| p.pow(e)).product::<u128>()*r,q.unsigned_abs());
            if let Some(stored_r) = stored.get(&pos) { assert_eq!(*stored_r,r); }
            merged.clear();
            merged.extend_from_slice(&a_powers);
            merged.extend_from_slice(&powers);
            merged.sort_unstable();
            merged.dedup_by(|b,a| if a.0==b.0 { a.1+=b.1; true } else { false });
            output.clear();
            write!(output,"{ord}\t{pos}\t{x}\t{}\t",u8::from(q<0)).unwrap();
            describe(&merged,&mut output);
            write!(output,"\t{r}\t").unwrap();
            describe(&ext,&mut output);
            writeln!(output,"\t{}",u8::from(stored.contains_key(&pos))).unwrap();
            result.write_all(output.as_bytes())?;
        }
    }
    result.flush()
}
