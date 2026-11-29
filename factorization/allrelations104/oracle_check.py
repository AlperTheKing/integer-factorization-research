"""Independent direct division checks on predetermined lattice positions."""
import argparse
import csv
from collections import Counter
from math import isqrt
from pathlib import Path

LIMIT = 1 << 20


def prime_table(limit):
    good = bytearray([1])*limit
    good[:2] = b"\0\0"
    for i in range(2,isqrt(limit-1)+1):
        if good[i]:
            good[i*i::i] = b"\0"*len(good[i*i::i])
    return good, [p for p in range(2,limit) if good[p]]


def classify(r, good, primes):
    if r == 1:
        return (1,1)
    if r < LIMIT and good[r]:
        return (1,r)
    if r > (LIMIT-1)**2:
        return None
    # The first divisor in this table is prime; only its partner remains to be checked.
    hi = isqrt(r)
    for p in primes:
        if p > hi:
            return None
        if r % p == 0:
            q = r//p
            return (p,q) if q < LIMIT and good[q] else None
    return None


def check(expanded, ledger, labels, dest):
    good, primes = prime_table(LIMIT)
    truth = {r["n_hex"]:sorted((int(r["p_hex"],16),int(r["q_hex"],16))) for r in labels}
    stops = {}
    for r in ledger:
        hx = r["n_hex"]
        if [int(r["factor"]),int(r["cofactor"])] != truth[hx]:
            raise ArithmeticError("gcd factors disagree with independent public manifest")
        stops[hx,r["method"]] = int(r["first_factor_poly"]), int(r["first_factor_index"])
    writer = csv.writer(dest,delimiter="\t",lineterminator="\n")
    writer.writerow("bits n_hex positions_checked full single square double absent opaque_only all_solutions_verified".split())
    for line in expanded:
        t,*v=line.split()
        if t=="I":
            bits=int(v[2]); hx=v[3]; n=int(hx,16)
            counts=Counter()
            poly=0
            cases={end[0] for (h,method),end in stops.items() if h==hx}
        elif t=="P":
            length,disp,a,b,k,ev,pmax,*fb=map(int,v)
            poly+=1
            # Exhaust 3 complete first polynomials; sample fixed grid in all others.
            # In addition test every reported productive position.
            relevant={end[1] for (h,method),end in stops.items() if h==hx and end[0]==poly}
            if poly==1 and bits in (72,88,104):
                relevant.update(range(length))
            elif poly==1 or poly in cases:
                relevant.update(range(0,length,257))
            rows={}
        elif t=="R":
            i,r,p,q=map(int,v)
            if i in relevant:
                rows[i]=r,p,q
        elif t=="C":
            for i in sorted(relevant):
                y=a*(i-disp)+b
                signed,div=divmod(y*y-k*n,a)
                if div: raise ArithmeticError("nonintegral Q")
                rem=abs(signed)
                for ell in fb:
                    while rem%ell==0:
                        rem//=ell
                pair=classify(rem,good,primes)
                expected=None
                kind="absent"
                if pair:
                    p,q=pair
                    expected=rem,p,q
                    kind=("full" if q==1 else "single" if p==1 else "square" if p==q else "double")
                elif rem==1 or pmax<rem<LIMIT:
                    expected=rem,0,0
                    kind="opaque_only"
                if expected!=rows.get(i):
                    raise ValueError((hx,poly,i,"misclassified",rem,expected,rows.get(i)))
                counts[kind]+=1
        elif t=="Z":
            writer.writerow([bits,hx,sum(counts.values()),
                       *(counts[c] for c in ("full","single","square","double","absent","opaque_only")),
                       sum(h==hx for h,m in stops)])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("expanded","ledger","public_manifest","output"):
        ap.add_argument(name,type=Path)
    o=ap.parse_args()
    with (o.expanded.open() as src, o.ledger.open() as ledger, o.public_manifest.open() as labels,
          o.output.open("w") as dest):
        check(src,csv.DictReader(ledger,delimiter="\t"),csv.DictReader(labels,delimiter="\t"),dest)
