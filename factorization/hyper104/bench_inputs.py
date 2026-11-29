"""Generate width-stratified ordinary, near-equal, and near-rational synthetic products."""
import argparse
from math import isqrt
from pathlib import Path
import random
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"lp104"))
from inputs import draw_candidate_prime

SEEDS=(104911,104917)
RATIOS=((3,2),(4,3),(5,3),(5,4),(7,4),(7,5),(7,6),(8,5))
BUCKETS=((0,0),(1,3),(4,15),(16,63),(64,255),(256,1023),(1024,4095),(4096,16383),(16384,32767))


def next_candidate(n):
    x=n|1
    while True:
        odd=x-1
        while odd%2==0:
            odd//=2
        for a in (2,3,5,7,11,13,17):
            v=pow(a,odd,x)
            if v in (1,x-1):
                continue
            e=odd
            while e<x-1 and v!=x-1:
                v=v*v%x
                e*=2
            if v!=x-1:
                break
        else:
            return x
        x+=2


def make_input(seed, i, panel):
    rng=random.Random(f"hyper104:{seed}:{panel}:{i}")
    bits=72+i%33
    if panel=="ordinary":
        while True:
            p=draw_candidate_prime((bits+1)//2,rng)
            q=draw_candidate_prime(bits//2,rng)
            if p!=q and (p*q).bit_length()==bits:
                return min(p,q),max(p,q),1,1
    u,v=(1,1) if panel=="close" else RATIOS[(i+SEEDS.index(seed))%len(RATIOS)]
    lo,hi=BUCKETS[(i+3*SEEDS.index(seed))%len(BUCKETS)]
    while True:
        p=next_candidate(isqrt(rng.randrange(1<<(bits-1),1<<bits)*v//u))
        target=rng.randint(lo,hi)
        # For t=(sqrt(vq)-sqrt(up))^2 invert vq=up+t+2 sqrt(up t).
        q=next_candidate(max(p+2,(u*p+target+isqrt(4*u*p*target)+v-1)//v))
        n=p*q
        at=u*p+v*q-1-isqrt(4*u*v*n-1)
        if n.bit_length()==bits and lo<=at<=hi:
            return p,q,u,v


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gp",default="gp")
    args=ap.parse_args()
    rows=[]
    for seed in SEEDS:
        for i in range(66):
            for j,panel in enumerate(("ordinary","close","rational")):
                p,q,u,v=make_input(seed,i,panel)
                n=p*q
                off=u*p+v*q-1-isqrt(4*u*v*n-1)
                rows.append((seed,3*i+j,n.bit_length(),n,p,q,panel,u,v,off))
    if len(set(r[3] for r in rows))!=len(rows):
        raise ValueError("duplicate product")
    script="".join(f"print(isprime({r[4]})*isprime({r[5]}))\n" for r in rows)
    run=subprocess.run([args.gp,"-qf"],input=script,text=True,capture_output=True,check=True)
    if run.stderr or run.stdout.splitlines()!=["1"]*len(rows):
        raise ValueError("PARI factor certification failed")
    print("seed","id","bits","n_hex","p_hex","q_hex","panel","u","v","target_offset",sep="\t")
    for seed,i,b,n,p,q,*rest in rows:
        print(seed,i,b,f"{n:x}",f"{p:x}",f"{q:x}",*rest,sep="\t")


if __name__=="__main__":
    main()
