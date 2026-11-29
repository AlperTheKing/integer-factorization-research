"""Generate and prove ordinary and last-coefficient-pair modular collision products."""
import argparse
from math import isqrt
import random
import subprocess

from bench_inputs import draw_candidate_prime, next_candidate

SEEDS=(105037,105049)
PANELS=("ordinary","short87","long87")


def sample(seed,bits,panel):
    rng=random.Random(f"collective104:{seed}:{bits}:{panel}")
    while True:
        if panel=="ordinary":
            p,q=sorted((draw_candidate_prime(bits//2,rng),draw_candidate_prime((bits+1)//2,rng)))
        else:
            x=rng.randrange(1<<(bits-1),1<<bits)
            p=next_candidate(isqrt(100*x//206))
            lo,hi=(0,16384) if panel=="short87" else (16384,65536)
            t=2*(p-1)+rng.randrange(lo,hi)
            q=next_candidate((7*p+t+isqrt(28*p*t))//8)
        n=p*q
        if p==q or n.bit_length()!=bits:
            continue
        actual=8*q+7*p-1-isqrt(224*n-1)-2*(p-1)
        if panel!="ordinary" and not lo<=actual<hi:
            continue
        return n,p,q,actual


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gp",default="gp")
    args=ap.parse_args()
    data=[]
    for seed in SEEDS:
        for bits in range(72,105):
            for idx,panel in enumerate(PANELS):
                n,p,q,offset=sample(seed,bits,panel)
                data.append((seed,3*(bits-72)+idx,bits,n,p,q,panel,offset))
    assert len({r[3] for r in data})==198
    cmd="".join(f"print(isprime({p})*isprime({q}))\n" for _,_,_,_,p,q,_,_ in data)
    check=subprocess.run([args.gp,"-qf"],input=cmd,text=True,check=True,capture_output=True)
    assert not check.stderr and check.stdout.splitlines()==["1"]*198
    print("seed","id","bits","n_hex","p_hex","q_hex","panel","alias_offset",sep="\t")
    for seed,i,b,n,p,q,panel,j in data:
        print(seed,i,b,f"{n:x}",f"{p:x}",f"{q:x}",panel,j,sep="\t")
