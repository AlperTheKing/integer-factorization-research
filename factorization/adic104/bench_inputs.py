"""Generate ordinary independent prime pairs for the matched p-adic sieve study."""
import argparse
import random
import subprocess
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"lp104"))
from inputs import draw_candidate_prime

SEEDS=(105211,105223)


def generate(seeds):
    cases=[]
    for seed in seeds:
        for i in range(66):
            bits=72+i%33
            rng=random.Random(f"adic104:{seed}:{i}")
            while True:
                p,q=sorted((draw_candidate_prime(bits//2,rng),draw_candidate_prime((bits+1)//2,rng)))
                if p!=q and (p*q).bit_length()==bits:
                    break
            cases.append((seed,i,bits,p*q,p,q))
    assert len({r[3] for r in cases})==len(cases)
    return cases


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gp",default="gp")
    ap.add_argument("--seeds",nargs="+",type=int,default=SEEDS)
    args=ap.parse_args()
    rows=generate(args.seeds)
    script="".join(f"print(isprime({p})*isprime({q}))\n" for *_,p,q in rows)
    res=subprocess.run([args.gp,"-qf"],input=script,text=True,capture_output=True,check=True)
    if res.stderr or res.stdout.splitlines()!=["1"]*len(rows):
        raise ValueError("PARI could not certify the factor labels")
    print("seed","id","bits","n_hex","p_hex","q_hex",sep="\t")
    for seed,i,b,n,p,q in rows:
        print(seed,i,b,f"{n:x}",f"{p:x}",f"{q:x}",sep="\t")
