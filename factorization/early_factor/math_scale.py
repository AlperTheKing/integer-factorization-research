"""Find the order interval that an idealized cyclic-group continuation needs."""
from functools import cache
from fractions import Fraction
from itertools import combinations_with_replacement, product
from math import gcd, lcm, prod
import sys

from math_coverage import HERE, PARI_LIB, Pari, divisor_weights, population, write
BOUNDS=(256,1024,4096,65536)
SPLITS=("op","qr","st","opqrst")

def exponent(B):
    primes=bytearray([1])*(B+1)
    powers=[]
    for p in range(2,B+1):
        if not primes[p]:continue
        primes[2*p::p]=bytes(max(0,B//p-1))
        t=p
        while t<=B//p:t*=p
        powers.append(t)
    return prod(powers)

@cache
def success_dist(p,sgn,b,cut):
    h=(p-sgn)//gcd(p-sgn,exponents[b])
    weights=divisor_weights(factor(h))
    pr={t:Fraction(m,h) for t,m in weights if t<=cut}
    pr[0]=1-sum(pr.values())
    return pr

def split_probability(ps,b,cut):
    best=Fraction()
    for signs in product((-1,1),repeat=len(ps)):
        laws=[success_dist(p,s,b,cut) for p,s in zip(ps,signs)]
        same=0
        smallest=min(laws,key=len)
        for label in smallest:
            same+=prod(x.get(label,0) for x in laws)
        best=max(best,1-same)
    return best

def record(cases,panels,probs):
    ids=[i for i in cases if i[0] in panels]
    all_time=sum(cases[i]["wall"] for i in ids)
    eligible=sum(cases[i]["wall"] for i in ids if i in probs)
    max_ratio=all_time/(all_time-eligible)
    credit=sum(cases[i]["wall"]*float(1-(1-probs[i])**4) for i in ids if i in probs)
    return all_time/(all_time-credit),max_ratio

def main():
    global exponents,factor
    exponents={b:exponent(b) for b in BOUNDS}
    assert exponents[256]==lcm(*range(1,257))
    cases=population()
    oracle=Pari(PARI_LIB)
    @cache
    def factor(n):return tuple(oracle.factors(n)) if n>1 else ()
    try:
        eligible={i:sorted(c["fac"]) for i,c in cases.items() if 128<=c["operand"].bit_length()<=256}
        ceil=max(max(ps).bit_length()+1 for ps in eligible.values())
        result=[]
        for b in BOUNDS:
            for k in range(0,ceil+1):
                probabilities={i:split_probability(ps,b,1<<k) for i,ps in eligible.items()}
                for panels in SPLITS:
                    flow,free=record(cases,panels,probabilities)
                    result.append(dict(first_bound=b,order_cap_bits=k,panels=panels,
                                       four_point_optimistic_free_ratio=flow,free_all_eligible=free))
                success_dist.cache_clear()
    finally:oracle.lib.pari_close()
    write("math_scale.tsv",result)
    thresholds=[]
    for b in BOUNDS:
        for panels in SPLITS:
            subset=[r for r in result if r["first_bound"]==b and r["panels"]==panels]
            row=dict(first_bound=b,panels=panels,free_all_eligible=subset[0]["free_all_eligible"])
            for threshold,key in ((1.1,"x1p1"),(2,"x2"),(10,"x10"),(20,"x20")):
                row[key]=next((r["order_cap_bits"] for r in subset if r["four_point_optimistic_free_ratio"]>=threshold),"NA")
            thresholds.append(row)
            if panels=="opqrst": print(row,flush=True)
    write("math_scale_thresholds.tsv",thresholds)

if __name__=="__main__":main()
