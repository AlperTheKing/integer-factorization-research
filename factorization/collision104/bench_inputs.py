"""Produce certified ordinary and modular-wrap synthetic semiprimes."""
import argparse
from math import isqrt
from pathlib import Path
import random
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hyper104.bench_inputs import draw_candidate_prime, next_candidate

SEEDS = (105011,105019)
PANELS = ("ordinary","ordinary","spread","near2","far2")


def sample(seed, bits, kind):
    panel = PANELS[kind]
    rng = random.Random(f"collision104:{seed}:{bits}:{kind}")
    while True:
        if panel == "ordinary":
            p,q = sorted((draw_candidate_prime(bits//2,rng),draw_candidate_prime((bits+1)//2,rng)))
        else:
            x = rng.randrange(1 << (bits-1), 1 << bits)
            p = next_candidate(isqrt(x*5//29))
            if panel == "spread":
                q = next_candidate(rng.randrange(5*p,7*p))
                if q > 7*p:
                    continue
            else:
                lo,hi = (0,128) if panel=="near2" else (128,2048)
                target = 2*(p-1) + rng.randrange(lo,hi)
                q = next_candidate(p+target+isqrt(4*p*target))
        n=p*q
        if p==q or n.bit_length()!=bits:
            continue
        wrap = p + q - isqrt(4*n-1) - 1 - 2*(p-1)
        if panel in ("near2","far2") and not lo <= wrap < hi:
            continue
        return n,p,q,wrap


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gp",default="gp")
    args=parser.parse_args()
    rows=[]
    for seed in SEEDS:
        for bits in range(72,105):
            for kind,panel in enumerate(PANELS):
                n,p,q,j=sample(seed,bits,kind)
                rows.append((seed,5*(bits-72)+kind,bits,n,p,q,panel,j))
    assert len({r[3] for r in rows})==330
    run=subprocess.run([args.gp,"-qf"],input="".join(f"print(isprime({p})*isprime({q}))\n" for _,_,_,_,p,q,_,_ in rows),
                       text=True,capture_output=True,check=True)
    if run.stderr or run.stdout.splitlines()!=["1"]*len(rows):
        raise ValueError("PARI certification failed")
    print("seed","id","bits","n_hex","p_hex","q_hex","panel","alias_offset",sep="\t")
    for s,i,b,n,p,q,panel,j in rows:
        print(s,i,b,f"{n:x}",f"{p:x}",f"{q:x}",panel,j,sep="\t")
