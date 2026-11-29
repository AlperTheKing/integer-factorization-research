"""Finite upper bounds for local collision hits, including small orders of 2."""
from fractions import Fraction
from functools import lru_cache
from math import gcd,isqrt
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"hyper104"))
from population import bounds as geometric_counts, counts, ceildiv
from reach import pairs


@lru_cache(None)
def wheel_options():
    m,phi=1,1
    options=[(m,phi)]
    for r in (2,3,5,7,11,13,17,19,23):
        m*=r
        phi*=r-1
        options.append((m,phi))
    return options


def aliases(P,Q,order,terms,a,b):
    """Uniform upper bound on eligible prime q in [Q,2Q) for one fixed p in [P,2P)."""
    # Only positive multiples of order are counted here. u=0 has the ordinary
    # square geometry and is counted across all pairs by the previous study.
    far=max(2*a*Q+b*P,a*Q+2*b*P)-isqrt(8*a*b*P*Q)
    K=far//order
    if not K:
        return 0
    plus=int(2*a*Q>b*P)
    minus=int(2*b*P>a*Q)
    branches=plus+minus
    # At a positive multiple of order, one complete H-window has real q
    # length <= (H/a)*(plus+branches*sqrt(bp/order)) across the branches.
    root=isqrt((2*b*P)//order)+1
    # The two possible left-boundary windows are handled explicitly. Each
    # subsequent one is charged to the disjoint preceding full period.
    length=Fraction(terms*Q,order)+Fraction(2*terms*(plus+branches*root),a)
    intervals=branches*K
    return min((length*phi/m+phi*intervals).__floor__() for m,phi in wheel_options())


def one_direction(P,Q,chosen,terms,total_p,total_q):
    # Allocate the maximum possible number of primes to the smallest order
    # bins. The per-prime alias bound is nonincreasing with the order threshold.
    exponent=P.bit_length()-1
    assert P==1<<exponent
    low=1
    filled=0
    upper=0
    previous=total_q
    while filled<total_p:
        high=max(low+1,17*low//16)
        # Every p with ord_p(2)<high divides the integer product of 2^j-1
        # over 1<=j<high. Each costs at least log2(P) in its binary logarithm.
        capacity=min(total_p,high*(high-1)//(2*exponent))
        if capacity>filled:
            hit=total_q if low<=terms else min(total_q,sum(
                aliases(P,Q,low,terms,a,b) for a,b in chosen))
            assert hit<=previous
            previous=hit
            upper+=(capacity-filled)*hit
            filled=capacity
        low=high
    return upper


def population(bits,prefix,terms):
    P,Q=1<<(bits//2-1),1<<((bits+1)//2-1)
    chosen=pairs(8)[:prefix]
    # An unwrapped event modulo q reverses the coefficients in the sum;
    # all factor decompositions are included in the geometric upper bound.
    geo,lower=geometric_counts(bits,[(k,terms) for k in sorted({a*b for a,b in chosen})])
    cp,cq=counts(P,2*P-1)[1],counts(Q,2*Q-1)[1]
    extra=one_direction(P,Q,chosen,terms,cp,cq)
    extra+=one_direction(Q,P,chosen,terms,cq,cp)
    return geo,extra,lower


def check():
    # Direct integer inverse-window tests, with exactly known primes. The
    # analytic inequality covers any integer period, including non-orders.
    trials=0
    for P,Q in ((64,64),(64,128),(128,64),(128,256)):
        ps=[p for p in range(P,2*P) if all(p%d for d in range(2,isqrt(p)+1))]
        qs=[p for p in range(Q,2*Q) if all(p%d for d in range(2,isqrt(p)+1))]
        for a,b in pairs(5):
            for order in (5,13,29,53,127,251):
                for h in (1,3):
                    upper=aliases(P,Q,order,h,a,b)
                    for p in ps:
                        offsets=[a*q+b*p-1-isqrt(4*a*b*p*q-1) for q in qs]
                        assert sum(j>=order and j%order<h for j in offsets)<=upper
                        trials+=1
    return trials


if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check",action="store_true")
    args=ap.parse_args()
    if args.check:
        print("small_cases",check(),sep="\t")
        raise SystemExit
    print("bits","pairs","terms","geometric_upper","wrapped_upper","pair_lower","all_upper_ppm",sep="\t")
    for bits in (72,80,88,96,104):
        for prefix in (1,9,43):
            for h in (128,2048):
                geo,extra,den=population(bits,prefix,h)
                print(bits,prefix,h,geo,extra,den,min(10**6,ceildiv((geo+extra)*10**6,den)),sep="\t")
