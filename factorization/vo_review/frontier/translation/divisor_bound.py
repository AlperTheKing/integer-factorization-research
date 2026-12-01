"""Check the product-of-primes bounds for every published sibling edge."""
import csv
import gzip
from bisect import bisect_right
from collections import defaultdict
from itertools import accumulate
from math import gcd
from operator import mul
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FRONT = HERE.parent


def reads(path):
    with (gzip.open(path,"rt") if path.suffix==".gz" else path.open()) as f:
        return [{k:int(v) for k,v in r.items()} for r in csv.DictReader(f,delimiter="\t")]


def bound(a,b_old,b_new,d,w,sign,products,weights):
    delta = b_new-sign*b_old
    if delta % (2*a) == 0:
        raise ValueError("equivalent signed representatives")
    h = 2*a*w + abs(delta)
    hcap = h//gcd(2*a,delta)
    vcap = (h*h+4*abs(d))//gcd(2*a,delta*delta-4*d)
    # products[0] = 1. Compatible primes divide the product of two coprime-
    # support parts, and fully matched primes also divide the first part.
    full = bisect_right(products,hcap)-1
    union = bisect_right(products,hcap*vcap)-1
    return weights[full]+weights[union]


def main():
    base = defaultdict(dict)
    for r in reads(FRONT/"capture/bases.tsv"):
        base[r["idx"]][r["index"]] = r["p"]
    by_poly = {}
    for name in ("primary_polynomials.tsv.gz","confirmation_polynomials.tsv.gz"):
        for r in reads(FRONT/name):
            by_poly[r["idx"],r["ordinal"]] = r
    families = {}
    counts = defaultdict(lambda:[0,0,0,0])
    for edge in reads(HERE/"oracle/siblings.tsv.gz"):
        i,f = edge["idx"],edge["family"]
        old,new = (by_poly[i,edge[k]] for k in ("source","target"))
        a,w,d = old["a"],old["w"],old["k"]*old["n"]
        assert old["family"]==new["family"]==f and a==new["a"] and w==new["w"]
        if (i,f) not in families:
            active = [base[i][j] for j in range(old["sieve_start"],old["fb_size"])
                      if a%base[i][j] != 0]
            assert active==sorted(set(active)) and min(active)>2
            products=[1,*accumulate(active,mul)]
            weights=[0,*accumulate((w+p-1)//p for p in active)]
            families[i,f]=products,weights
        products,weights=families[i,f]
        bounds=[bound(a,old["b"],new["b"],d,w,s,products,weights) for s in (1,-1)]
        observed=[edge["best_translation"],edge["best_reflection"]]
        assert all(actual<=cap for actual,cap in zip(observed,bounds))
        row=counts[i]
        row[0]+=1
        row[1]+=sum(observed)
        row[2]+=sum(bounds)
        row[3]=max(row[3],max(bounds))
    out=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    out.writerow(["idx","sibling_pairs","sum_of_individual_signed_maxima","sum_of_product_bounds","largest_single_edge_bound"])
    for i,values in sorted(counts.items()):
        out.writerow([i,*values])


if __name__ == "__main__":
    main()
