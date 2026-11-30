"""Recompute all finite relation counts and check the native modular arithmetic."""
import argparse
import math
from pathlib import Path
import random
import subprocess
import tempfile
from solver_study import ARMS, HERE, read
BASE=[p for p in range(2,98) if all(p%d for d in range(2,math.isqrt(p)+1))]

def decomposition(value):
    labels={-1} if value<0 else set()
    t=abs(value)
    if not t:return None
    square=1
    for p in BASE:
        exponent=0
        while t%p==0:
            t//=p;exponent+=1
        if exponent%2:labels.add(p)
        square*=p**(exponent//2)
    root=math.isqrt(t)
    if root*root==t:square*=root
    elif t<=16384:labels.add(t)
    else:return None
    assert square**2*math.prod(labels)==value
    return labels

def check(inputs,raw):
    groups={(r['n_hex'],int(r['exponent'])):r for r in raw}
    count=0
    for r in inputs:
        ns=r['n_hex'];n=int(ns,16);labels=set();accepted=0
        for k in [1,3,5,190]:
            s=math.isqrt(k*n)
            for y in range(s-511,s+513):
                if y<=0:continue
                label=decomposition(y*y-k*n)
                if label is not None:
                    accepted+=1;labels.update(label)
        for e in ARMS[1:]:
            row=groups[ns,e]
            images={pow(int(b),e,n) for b in labels}-{1}
            assert (accepted,len(labels),len(labels)-len(images))==tuple(int(row[k]) for k in ('rows','labels','merges'))
        count+=accepted
    for r in raw:assert int(r['n_hex'],16)==int(r['p_hex'],16)*int(r['q_hex'],16)
    return count

def arithmetic():
    # Append a test-only stream interface to the same source. Python's arbitrary
    # precision multiplication and three-argument pow provide an independent oracle.
    main='''
fn main() {
    use std::io::{self,BufRead};
    for line in io::stdin().lock().lines().map_while(Result::ok) {
        let v:Vec<u128>=line.split_whitespace().map(|z|z.parse().unwrap()).collect();
        println!("{} {}",mul_mod(v[0],v[1],v[2]),pow_mod(v[0],v[3] as u32,v[2]));
    }
}
'''
    rng=random.Random(402911)
    vectors=[]
    for bits in (24,72,80,96,104):
        for _ in range(128):
            n=rng.getrandbits(bits)|(1<<(bits-1))|1
            vectors.append((rng.randrange(n),rng.randrange(n),n,rng.choice([1,3,63,45045])))
            vectors.append((n-1,n-1,n,45045))
    with tempfile.TemporaryDirectory() as temp:
        src=Path(temp)/'check.rs';exe=Path(temp)/'check'
        src.write_text((HERE/'solver.rs').read_text()+main)
        subprocess.run(['rustc','--edition=2021','-O',src,'-o',exe],check=True)
        data=''.join('%d %d %d %d\n'%v for v in vectors)
        cmd=subprocess.run([exe],input=data,capture_output=True,text=True,check=True)
        for (a,b,n,e),line in zip(vectors,cmd.stdout.splitlines(),strict=True):
            assert tuple(map(int,line.split()))==(a*b%n,pow(a,e,n))
    return len(vectors)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results',type=Path)
    p=parser.parse_args().results
    print('accepted rows',check(read(p/'solver-inputs.tsv'),read(p/'solver-calls.tsv.gz')))
    print('arithmetic vectors',arithmetic())
