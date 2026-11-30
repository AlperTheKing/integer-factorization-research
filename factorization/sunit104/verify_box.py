"""Independent full-row factorizations and signed parity check of the Rust determinant box."""
import argparse
import csv
from functools import cache
from math import gcd,isqrt
from pathlib import Path
from random import Random
import subprocess
import tempfile

RADIUS=64
V=4
MASK=(1<<128)-1
HERE=Path(__file__).resolve().parent

WRAPPER=r'''
mod tested {
    include!(SOURCE);
    pub fn wide(n:u128,v:u32,d:i32,p:u32) {
        let x=Wide::at(n,v,d);
        let (q,r)=x.div_rem(p);
        println!("{} {} {} {} {} {}",x.hi,x.lo,q.hi,q.lo,r,x.exact_sqrt().unwrap_or(0));
    }
    pub fn square(hi:u64,lo:u128) {
        println!("{}",Wide{hi,lo}.exact_sqrt().unwrap_or(0));
    }
    pub fn modular(a:u128,b:u128,n:u128) { println!("{}",mul_mod(a,b,n)); }
}
use std::io::{self,BufRead};
fn main() {
    for l in io::stdin().lock().lines() {
        let text=l.unwrap();
        let s:Vec<_>=text.split_whitespace().collect();
        match s[0] {
            "B"=>{let x=tested::scan(s[1].parse().unwrap(),&tested::BoxSpec::new(s[2].parse().unwrap(),s[3].parse().unwrap()));
                println!("{} {} {} {} {} {}",x.total,x.eligible,x.rank,x.deps,x.splitting_deps,x.factor.unwrap_or(0));},
            "W"=>tested::wide(s[1].parse().unwrap(),s[2].parse().unwrap(),s[3].parse().unwrap(),s[4].parse().unwrap()),
            "S"=>tested::square(s[1].parse().unwrap(),s[2].parse().unwrap()),
            "M"=>tested::modular(s[1].parse().unwrap(),s[2].parse().unwrap(),s[3].parse().unwrap()),
            _=>panic!(),
        }
    }
}
'''


def prime_list(end):
    sieve=bytearray([1])*(end+1);sieve[0:2]=bytes(2)
    for i in range(2,isqrt(end)+1):
        if sieve[i]:sieve[i*i::i]=bytes((end-i*i)//i+1)
    return [i for i,b in enumerate(sieve) if b]


PRIMES=prime_list(1<<17)


@cache
def parity(x):
    keys=set()
    for p in PRIMES:
        if p*p>x:break
        while x%p==0:
            x//=p;keys^={p}
    if x>1:keys^={x}
    return keys


def factors():
    rng=Random(157343)
    cases=[]
    for bits in (24,28,32):
        valid=[p for p in PRIMES if p.bit_length()==bits//2]
        vals=set(valid)
        p=next(p for p in valid if p+6 in vals and (p*(p+6)).bit_length()==bits)
        cases.append(('constructed',p,p+6))
        for i in range(2):
            while True:
                p,q=sorted(rng.sample(valid,2))
                if (p*q).bit_length()==bits and (q-p)//2>isqrt(RADIUS):break
            cases.append(('random',p,q))
    return cases


def full_oracle(n):
    basis={};rows=[];good=[];nd=0
    # The determinant bound, its prime list and its rough-part square test are
    # deliberately absent. Factor both unsigned operands to completion.
    for v in range(1,V+1):
        for d in range(-RADIUS,RADIUS+1):
            if not d or gcd(v,d)!=1:continue
            u=n*v+d
            vector=parity(u)^parity(abs(d))
            if d<0:vector.add(-1)
            idx=len(rows);rows.append((u,d))
            mix=1<<idx
            while vector:
                col=min(vector)
                if col not in basis:
                    basis[col]=(vector,mix);break
                old,key=basis[col]
                vector=vector^old;mix^=key
            else:
                nd+=1
                a=b=1
                while mix:
                    j=(mix&-mix).bit_length()-1;mix&=mix-1
                    w,e=rows[j];a*=w*e;b=b*abs(e)%n
                assert a>0 and isqrt(a)**2==a
                x=isqrt(a)%n
                assert (x*x-b*b)%n==0
                g=gcd(x-b,n)
                assert g*gcd(x+b,n)==n
                if 1<g<n:good.append(g)
    assert len(basis)+nd==len(rows)
    return len(rows),len(basis),nd,good


def wide_cases():
    rng=Random(157337);out=[]
    for i in range(100):
        n=MASK-rng.randrange(10000) if i<50 else rng.getrandbits(128)|1<<127
        v=rng.choice((1,2,3,4));d=rng.randrange(-4096,4097);p=rng.choice((2,3,5,31,257,32749))
        x=n*v+d;q,r=divmod(x,p);s=isqrt(x)
        out.append((f'W {n} {v} {d} {p}',[x>>128,x&MASK,q>>128,q&MASK,r,s if s*s==x else 0]))
        a,b=(rng.randrange(n) for _ in range(2))
        out.append((f'M {a} {b} {n}',[a*b%n]))
    for r in [(1<<64)-1,1<<64,(1<<64)+1,(1<<65)-1,1<<65,(1<<65)+1]+[rng.randrange(1<<64,1<<65) for _ in range(40)]:
        for delta in (-1,0,1):
            x=r*r+delta
            out.append((f'S {x>>128} {x&MASK}',[0 if delta else r]))
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    cases=factors()
    extra=wide_cases()
    inputs=[f'B {p*q} {V} {RADIUS}' for name,p,q in cases]+[s for s,_ in extra]
    with tempfile.TemporaryDirectory() as temp:
        work=Path(temp);src=work/'main.rs';exe=work/'verify'
        src.write_text(WRAPPER.replace('SOURCE','r#"'+str((HERE/'box_search.rs').resolve())+'"#'))
        subprocess.run(['rustc','--edition=2021','-O',src,'-o',exe],check=True)
        r=subprocess.run([exe],input='\n'.join(inputs)+'\n',capture_output=True,text=True,check=True)
        assert not r.stderr
    output=[[int(x) for x in line.split()] for line in r.stdout.splitlines()]
    assert len(output)==len(inputs)
    for (_,expected),got in zip(extra,output[len(cases):],strict=True):assert expected==got
    records=[]
    for (name,p,q),r in zip(cases,output[:len(cases)],strict=True):
        n=p*q;total,rank,nullity,good=full_oracle(n)
        t,kept,rk,deps,successes,fac=r
        assert min(p,q)>RADIUS and t==total and rank==total-kept+rk and deps==nullity
        assert bool(good)==bool(successes)==bool(fac)
        assert all(g in (p,q) for g in good) and (not fac or fac in (p,q))
        if name=='constructed':
            x=(p+q)//2;y=(q-p)//2
            assert x*x==n+y*y and 0<y*y<=RADIUS and gcd(x-y,n)==p and int(bool(fac))==1
        records.append([name,n.bit_length(),n,p,q,V,RADIUS,total,rank,nullity,len(good),kept,rk,deps,successes,fac])
    with a.output.open('x') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('fixture bits n p q max_v radius rows full_rank full_nullity full_splitting_basis rust_eligible rust_projected_rank rust_nullity rust_splitting_basis rust_factor'.split())
        w.writerows(records)
    print(len(cases),'matrices;',len(extra),'independent wide arithmetic checks')


if __name__=='__main__':main()
