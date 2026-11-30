"""Small independent exhaustive checks of the endpoint criterion and cyclic probabilities."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import gcd, lcm
import baseline


def matrix_trace(t, e, n):
    def mul(v,w):
        a,b,c,d=v
        x,y,z,j=w
        return tuple(x%n for x in (a*x+b*z,a*y+b*j,c*x+d*z,c*y+d*j))
    a, b=(1,0,0,1),(t,-1,1,0)
    while e:
        if e%2:
            a=mul(a,b)
        b=mul(b,b)
        e//=2
    return (a[0]+a[3])%n


def check():
    baseline.E = lcm(*range(1,8))
    baseline.STAGE2 = [11,13,17,19,23,29,31]
    for m in range(1,240):
        r=m//gcd(m,baseline.E)
        counts=Counter()
        for x in range(m):
            order=m//gcd(m,x*baseline.E)
            counts[order if order==1 or order in baseline.STAGE2 else 0]+=1
        assert Fraction(counts[1],m)==Fraction(1,r)
        for ell in baseline.STAGE2:
            assert Fraction(counts[ell],m)==(Fraction(ell-1,r) if r%ell==0 else 0)
    primes=[p for p in baseline.PRIMES if 41<=p<=263]
    total=0
    states=Counter()
    for p,q in combinations(primes,2):
        n=p*q
        for t,lucas in ((2,False),(3,True),(5,True)):
            if lucas and gcd(t*t-4,n)!=1: continue
            x,_=baseline.stage(p,t,lucas)
            y,_=baseline.stage(q,t,lucas)
            base=matrix_trace(t,baseline.E,n) if lucas else pow(t,baseline.E,n)
            endpoints=[matrix_trace(base,k,n)-2 if lucas else pow(base,k,n)-1
                       for k in [1,*baseline.STAGE2]]
            hit=any(1<gcd(value,n)<n for value in endpoints)
            assert hit==baseline.difference(x,y)
            states[x==y,min(x,y)==0]+=1
            total+=1
    assert len(states)==4
    print(f'239 cyclic groups and {total} semiprime/base fixtures passed; categories {dict(states)}')


if __name__=='__main__':
    check()
