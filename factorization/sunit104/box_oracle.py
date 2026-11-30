"""Exhaust all coprime bounded signed differences against a 12-prime numerator base and its superset."""
import argparse
from collections import Counter
import csv
from functools import cache
from math import gcd, isqrt, prod
from pathlib import Path
import sys

SMALL=(2,3,5,7,11,13,19,23,29,31,37,41)
BROAD=(2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97,101,103,107,109,113,127)
MAX_V=64
MAX_D=32768


def products(primes,limit):
    """Unique positive smooth integers, including 1."""
    vals=[1]
    for p in primes:
        for x in vals.copy():
            while x<=limit//p:
                x*=p
                vals.append(x)
    assert len(vals)==len(set(vals))
    return sorted(vals)


@cache
def domain():
    positive=products(BROAD,MAX_D)
    result=[]
    for v in products(SMALL,MAX_V):
        ds={d for d in positive if gcd(d,v)==1}
        result.append((v,ds))
    return result


@cache
def weight_table(p):
    w=(p-1).bit_length()                 # ceil(log2(p))
    return bytes(min(255,x+w) for x in range(256))


def smooth_possible(lo,hi):
    """Complete superset: a smooth u has sum(v_p(u)*ceil(log2(p))) >= ceil(log2(lo))."""
    assert 1<=lo<=hi
    width=hi-lo+1
    cut=(lo-1).bit_length()
    assert cut<=255
    score=bytearray(width)
    for p in BROAD:
        table=weight_table(p)
        m=p
        while m<=hi:
            i=(-lo)%m
            if i<width:
                if m>=width:
                    score[i]=table[score[i]]
                else:
                    score[i::m]=score[i::m].translate(table)
            m*=p
    flags=score.translate(bytes(0 if x<cut else 1 for x in range(256)))
    i=flags.find(1)
    while i!=-1:
        yield lo+i
        i=flags.find(1,i+1)


def valuations(x):
    assert x>0
    exps=[]
    for p in BROAD:
        e=0
        while x%p==0:
            x//=p
            e+=1
        exps.append(e)
    return x,tuple(exps)


@cache
def d_exps(d):
    rem,exps=valuations(abs(d))
    assert rem==1
    return exps


def collect(n):
    assert n>MAX_D
    found=[];screens=0
    for v,ds in domain():
        nv=n*v
        for u in smooth_possible(nv-MAX_D,nv+MAX_D):
            d=u-nv
            if abs(d) not in ds:continue
            screens+=1
            rem,ue=valuations(u)
            if rem==1:
                assert gcd(u,v)==gcd(u,abs(d))==gcd(abs(d),n)==1 and u-n*v==d
                in_small=all(not e or p in SMALL for p,e in zip(BROAD,ue))
                diff=tuple(a-b for a,b in zip(ue,d_exps(d)))
                found.append((v,d,u,in_small,diff))
    return found,screens


def direct(n):
    """Independent exhaustive validation: remove gcds against a primorial without logarithmic screening."""
    B=prod(BROAD)
    out=set()
    for v,ds in domain():
        for t in ds:
            for d in (-t,t):
                u=n*v+d
                rem=u
                while (g:=gcd(rem,B))>1:
                    rem//=g
                if rem==1:out.add((v,d,u))
    return out


def mask(row,d):
    return sum((e%2)<<(j+1) for j,e in enumerate(row)) + int(d<0)


def basis(data,low):
    pivots={};deps=[]
    for i,(_,d,_,_,row) in enumerate(data):
        bits=mask(row,d)
        subset=1<<i
        while bits:
            k=(bits & -bits if low else bits).bit_length()-1
            if k not in pivots:
                pivots[k]=(bits,subset)
                break
            b,s=pivots[k]
            bits^=b;subset^=s
        if not bits:deps.append(subset)
    assert len(pivots)+len(deps)==len(data)
    return len(pivots),deps


def split(data,n,subset):
    num=den=1;sgn=0
    for i,(_,d,u,_,_) in enumerate(data):
        if subset>>i&1:
            g=gcd(u,abs(d))
            assert g==1
            num*=u;den*=abs(d);sgn+=d<0
    assert not(sgn%2) and (num-den)%n==0
    g=gcd(num,den);num//=g;den//=g
    x,y=isqrt(num),isqrt(den)
    assert x*x==num and y*y==den and (x*x-y*y)%n==0
    g=gcd(x-y,n)
    assert gcd(x+y,n)==n//g
    return g if 1<g<n else 0


def profile(data,n):
    metrics=[]
    for low in (False,True):
        r,deps=basis(data,low)
        roots=[split(data,n,s) for s in deps]
        metrics.append((r,len(deps),next((d for d in roots if d),0)))
    assert metrics[0][:2]==metrics[1][:2] and bool(metrics[0][2])==bool(metrics[1][2])
    r,nullity,g=metrics[0]
    return [len(data),r,nullity,int(bool(g)),f'{min(g,n//g):x}' if g else '-']


def self_check():
    # A known nontrivial dependency qualifies for the full bounded family.
    n=131*223
    v=3;u=308**2;d=85**2
    assert u==n*v+d and v<=MAX_V and d<=MAX_D
    assert u in set(smooth_possible(n*v-MAX_D,n*v+MAX_D))
    rem,ue=valuations(u)
    assert rem==1 and all(not e or p in SMALL for p,e in zip(BROAD,ue))
    row=(v,d,u,True,tuple(a-b for a,b in zip(ue,d_exps(d))))
    assert profile([row],n)==[1,0,1,1,'83']
    # High prime powers at each end of a window may have few or no small-prime
    # neighbors. The sieve must still accumulate every power up to and including u.
    for u in (1<<71,1<<127,127**17):
        for lo,hi in ((u-19,u),(u,u+19)):
            assert u in set(smooth_possible(lo,hi))
    for lo,hi in ((1,1024),(9389,13511)):
        exhaustive={u for u in range(lo,hi+1) if valuations(u)[0]==1}
        assert exhaustive<=set(smooth_possible(lo,hi))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('panel',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--direct-check',action='store_true',help='independently enumerate the first and final panel inputs')
    a=ap.parse_args()
    self_check()
    with a.panel.open() as f:panel=list(csv.DictReader(f,delimiter='\t'))
    widths=Counter(int(r['bits']) for r in panel)
    assert list(sorted(widths))==[72,80,88,96,104,112,116,120,124,128] and set(widths.values())=={8}
    assert len({r['n_hex'] for r in panel})==80
    count=sum(2*len(ds) for _,ds in domain())
    assert len(domain())==56 and len(products(BROAD,MAX_D))==9931 and count==503952
    results=[]
    for i,r in enumerate(panel):
        n=int(r['n_hex'],16)
        assert n.bit_length()==int(r['bits']) and gcd(n,prod(BROAD))==1
        hits,screens=collect(n)
        if a.direct_check and i in (0,len(panel)-1):
            assert {(v,d,u) for v,d,u,_,_ in hits}==direct(n)
        restricted=profile([h for h in hits if h[3]],n)
        broad=profile(hits,n)
        for answer in (restricted,broad):
            assert answer[-1]=='-' or answer[-1] in (r['p_hex'],r['q_hex'])
        labels=[r[k] for k in ('seed','id','bits','n_hex')]
        results.append(labels+[count,screens]+restricted+broad)
        if (i+1)%16==0:print(f'{i+1}/80 checked',file=sys.stderr,flush=True)
    with a.output.open('x') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('seed id bits n_hex eligible_candidates broad_screen_survivors narrow_rows narrow_rank narrow_dependencies narrow_split narrow_factor_hex broad_rows broad_rank broad_dependencies broad_split broad_factor_hex'.split())
        w.writerows(results)


if __name__=='__main__':main()
