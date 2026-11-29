"""Generate the held-out balanced products from the committed random seeds."""
import argparse
import hashlib
import random
import re
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"lp104"))
from inputs import draw_candidate_prime

COMMITMENT="9adc5ea4e675fe4060fd85854c4b6707ddd4c4443b4c154293272731a26201d3"


def generate(seeds):
    rows=[]
    for panel,s in enumerate(seeds,1):
        for ident in range(66):
            b=72+ident%33
            rng=random.Random(f"independent-mpqs-comparison-v1:{s}:{ident}")
            while True:
                p,q=sorted((draw_candidate_prime(b//2,rng),draw_candidate_prime((b+1)//2,rng)))
                n=p*q
                if p!=q and n.bit_length()==b: break
            rows.append((panel,ident,b,n,p,q))
    if len({r[3] for r in rows})!=132:
        raise ValueError("duplicate products")
    return rows


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("seed_file",type=Path)
    ap.add_argument("--gp",default="gp")
    args=ap.parse_args()
    raw=args.seed_file.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=COMMITMENT or not re.fullmatch(rb"(?:[0-9a-f]{32}\n){2}",raw):
        raise ValueError("seed commitment mismatch")
    data=generate(raw.decode().splitlines())
    source="".join(f"print(isprime({p}) && isprime({q}))\n" for *_,p,q in data)
    gp=subprocess.run([args.gp,"-qf"],input=source,text=True,capture_output=True,check=True)
    if gp.stdout.splitlines()!=["1"]*len(data) or gp.stderr:
        raise ValueError("factor labels failed independent primality proof")
    print("panel","id","bits","n_hex","p_hex","q_hex",sep="\t")
    for panel,i,b,n,p,q in data:
        print(panel,i,b,f"{n:x}",f"{p:x}",f"{q:x}",sep="\t")
