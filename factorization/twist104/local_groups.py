"""Obtain the two invariant factors of each public prime-field Montgomery curve and twist."""
import argparse
import ast
import csv
from pathlib import Path
import sys
from local_orders import EllipticPari, character, trace_card


def invariants(pari,a,p,t):
    curve=f"ellinit([0,{a*t%p},0,{t*t%p},0],{p})"
    group=ast.literal_eval(pari.text(f"ellgroup({curve})"))
    if len(group)>2: raise ValueError("too many invariant factors")
    n1,n2=sorted([1]*(2-len(group))+group)
    card=trace_card(pari,a,p,t)
    if n1*n2!=card or n2%n1 or (p-1)%n1:
        raise ValueError("wrong finite elliptic group decomposition")
    return n1,n2


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("libpari",type=Path)
    ap.add_argument("inputs",type=Path)
    args=ap.parse_args()
    with args.inputs.open() as src:
        rows=[r for r in csv.DictReader(src,delimiter="\t") if
              int(r["seed"]) in (105211,105223) and int(r["id"])<=32]
    primes=sorted({int(r[k],16) for r in rows for k in ("p_hex","q_hex")})
    w=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    w.writerow(("prime","A","legendre","n1","n2"))
    pari=EllipticPari(args.libpari)
    try:
        for p in primes:
            if not pari.integer(f"isprime({p})"): raise ValueError("uncertified test prime")
            d=2
            while character(d,p)!=-1: d+=1
            for a in (5,9):
                total=0
                for s,t in ((1,1),(-1,d)):
                    n1,n2=invariants(pari,a,p,t)
                    w.writerow((p,a,s,n1,n2))
                    total+=n1*n2
                if total!=2*(p+1): raise ValueError("incompatible twist cardinalities")
    finally:
        pari.lib.pari_close()
