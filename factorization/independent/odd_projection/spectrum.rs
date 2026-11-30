// Retrospective diagnostic. Certified prime factors are used only to audit
// the kernels of raising to the selected exponent in each residue field.
use std::collections::HashMap;
use std::io::{self, BufRead};

fn primes(limit: usize) -> Vec<u64> {
    let mut sieve = vec![true; limit + 1];
    for i in 2..=limit.isqrt() {
        if sieve[i] {
            for j in (i*i..=limit).step_by(i) { sieve[j] = false; }
        }
    }
    (2..=limit).filter(|&i| sieve[i]).map(|i|i as u64).collect()
}

fn gcd(mut x: u64, mut y: u64) -> u64 {
    while y != 0 { (x, y) = (y, x % y); }
    x
}

fn kernel_size(p: u64, bound: u64, primes: &[u64]) -> u64 {
    let mut size = 1;
    let mut remaining = p-1;
    for &ell in primes.iter().skip(1).take_while(|x| **x <= bound) {
        let mut power = 1;
        while power <= bound/ell && remaining % ell == 0 {
            power *= ell;
            remaining /= ell;
        }
        size *= power;
    }
    assert!((p-1)%size == 0 && size%2 == 1);
    size
}

fn power(mut a: u64, mut e: u64, modulus: u64) -> u64 {
    let mut z = 1u64;
    let mul = |x:u64,y:u64| (x as u128*y as u128 % modulus as u128) as u64;
    while e>0 {
        if e&1!=0 {z=mul(z,a);}
        a=mul(a,a);
        e>>=1;
    }
    z
}

#[derive(Default)]
struct Counts {
    full: u64,
    local: u64,
    first_full: usize,
    first_local: usize,
    neutral: u64,
}

fn collisions(labels: &[i64], p:u64, q:u64, dp:u64, dq:u64) -> Counts {
    let map = |x:i64, prime:u64, d:u64| power(if x<0 {prime-1} else {x as u64},d,prime);
    let mut cp=HashMap::new();
    let mut cq=HashMap::new();
    let mut both=HashMap::new();
    let mut c=Counts::default();
    for (i,&label) in labels.iter().enumerate() {
        let a=map(label,p,dp);
        let b=map(label,q,dq);
        let f=both.entry((a,b)).or_insert(0u64);
        let l=cp.entry(a).or_insert(0u64);
        let r=cq.entry(b).or_insert(0u64);
        let unilateral=(*l-*f)+(*r-*f);
        if *f>0 && c.first_full==0 {c.first_full=i+1;}
        if unilateral>0 && c.first_local==0 {c.first_local=i+1;}
        c.full+=*f;
        c.local+=unilateral;
        if label!=1 && a==1 && b==1 {c.neutral+=1;}
        *f+=1; *l+=1; *r+=1;
    }
    c
}

fn main() {
    let ps=primes(16_384);
    let mut primes_only=vec![1,-1];primes_only.extend(ps.iter().map(|p| *p as i64));
    let mut superset=vec![1,-1];superset.extend(2..=16_384);
    println!("bits\tn_hex\tbound\tlabels\tcount\tkernel_p\tkernel_q\tfull_pairs\tproper_pairs\tfirst_full\tfirst_proper\tneutral");
    for row in io::stdin().lock().lines().map_while(Result::ok).skip(1) {
        let f: Vec<_>=row.split('\t').collect();
        let n=u128::from_str_radix(f[3],16).unwrap();
        let p=u64::from_str_radix(f[4],16).unwrap();
        let q=u64::from_str_radix(f[5],16).unwrap();
        assert_eq!(n,p as u128*q as u128);
        assert!(p>16_385 && q>16_385 && gcd(p,q)==1);
        for bound in [3,13,64,256,1024] {
            let dp=kernel_size(p,bound,&ps);
            let dq=kernel_size(q,bound,&ps);
            for (name,labels) in [("prime",&primes_only),("all",&superset)] {
                let c=collisions(labels,p,q,dp,dq);
                println!("{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",f[2],f[3],bound,name,labels.len(),dp,dq,c.full,c.local,c.first_full,c.first_local,c.neutral);
            }
        }
    }
}
