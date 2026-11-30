"""Verify the residue-class construction and measure its observable two-start policy."""
import argparse
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from math import gcd
from pathlib import Path


POINTS = (("2",30,1),("-24/5",-30,-1),("-3",15,2),("-2",10,3))


def cubic(x):
    return x*(x*x + 5*x + 1)


def character(d,n):
    if gcd(n,24)!=1:
        raise ValueError("modulus must be coprime to 24")
    if d==1: return 1
    if d==-1: return 1 if n%4==1 else -1
    if d==2: return 1 if n%8 in (1,7) else -1
    if d==3: return 1 if n%12 in (1,11) else -1
    raise ValueError(d)


def chosen(n):
    return next((s for s,b,d in POINTS[1:] if character(d,n)<0),"-24/5")


def verify_construction():
    from math import isqrt
    for s,b,d in POINTS:
        x=Fraction(s)
        for square in (cubic(x)/b,cubic(x)/(30*d)):
            if square <= 0 or any(isqrt(v)**2!=v for v in (square.numerator,square.denominator)):
                raise ArithmeticError("incorrect rational square class")
        # U = 9 b x + 15 b gives an integral short Weierstrass model.
        for power in (2,4):
            x=(x*x-1)**2/(4*cubic(x))
            if (9*b*x+15*b).denominator!=1:
                break
        else:
            raise ArithmeticError("missing infinite-order certificate")
    for r in range(1,24,2):
        if gcd(r,24)>1:
            continue
        chars=[character(d,r) for s,b,d in POINTS]
        if (min(chars[:3])>=0)!=(r%8==1) or (min(chars)>=0)!=(r==1):
            raise ArithmeticError("unexpected residue coverage")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("integer_orders",type=Path)
    ap.add_argument("rational_orders",type=Path)
    ap.add_argument("events",type=Path)
    args=ap.parse_args()
    verify_construction()
    cases=defaultdict(dict)
    for path in (args.integer_orders,args.rational_orders):
        with path.open() as src:
            for row in csv.DictReader(src,delimiter="\t"):
                if row["A"]=="5" and row["x"] in {s for s,b,d in POINTS}:
                    cases[row["n_hex"]].setdefault(int(row["prime"]),{})[row["x"]]=int(row["sign"])
    events={}
    with args.events.open() as src:
        for r in csv.DictReader(src,delimiter="\t"):
            if r["A"]=="5":
                events[r["n_hex"],int(r["B1"]),r["x"]]=int(r["divisor"])
    stats=defaultdict(Counter)
    for hx,groups in cases.items():
        n=int(hx,16)
        if len(groups)!=2 or len(set(groups))!=2:
            raise ValueError("expected two distinct primes")
        for p,starts in groups.items():
            if n%p or len(starts)!=4:
                raise ValueError("incomplete or incorrect prime data")
            for s,b,d in POINTS:
                if starts[s]!=starts["2"]*character(d,p):
                    raise ArithmeticError("wrong twist sign")
        selected=chosen(n)
        for bound in (64,128):
            for name,extra in (("fixed-minus",["-24/5"]),("residue-choice",[selected]),
                               ("fixed-three",["-24/5","-3"]),("fixed-four",["-24/5","-3","-2"])):
                starts=["2",*extra]
                seen=sum(len({chars[s] for s in starts})==2 for chars in groups.values())
                if name=="residue-choice" and n%24!=1 and seen!=1:
                    raise ArithmeticError("composite character did not force one flip")
                hit=next((events[hx,bound,s] for s in starts if events[hx,bound,s]),0)
                if hit and not (1<hit<n and n%hit==0):
                    raise ArithmeticError("invalid divisor")
                record=stats[bound,name]
                record["inputs"]+=1
                record[seen]+=1
                record["hits"]+=bool(hit)
    print("B1\tpolicy\tinputs\tneither_prime_flips\tone_prime_flips\tboth_primes_flip\tsplit_inputs")
    for (bound,name),counts in stats.items():
        if counts["inputs"]!=66:
            raise ValueError("incomplete panel")
        print(bound,name,counts["inputs"],*(counts[k] for k in (0,1,2,"hits")),sep="\t")


if __name__=="__main__":
    main()
