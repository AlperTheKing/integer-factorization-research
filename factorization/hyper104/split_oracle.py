"""Exact oracle for bounded factor-sum search on small synthetic semiprimes.

For A=ceil(2 sqrt(N)) and z in [0,L), write z=iM+jQ. Coprimality of
M and Q fixes j modulo M and hence i once a representative is chosen.
The first filter uses A+jQ modulo W, where W divides M, and the second
uses A+iM modulo Q. A collision for the unit base g tests whether
g**(N+1-A-z) is 1 modulo N. Every equal-key baby must be retained.

Centering j bounds |i-z/M| by Q/2 and preserves all admissible offsets.
The filtered giant count can change. In particular, for N=69, M=W=5,
Q=8, L=10, the true z=9 moves from i=-3 to i=5. The number of giants
visited before finding the factor grows from one to two in center-out order.
"""
from argparse import ArgumentParser
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from itertools import combinations
from math import gcd,isqrt
from pathlib import Path
import csv


def ceildiv(x,y):
    return -((-x)//y)


def origin(n):
    return 1+isqrt(4*n-1)


@cache
def admissible(n,m):
    if m<1 or gcd(n,m)!=1:raise ValueError('residue inversion requires a positive modulus coprime to N')
    if m==1:return frozenset((0,))
    return frozenset((x+n*pow(x,-1,m))%m for x in range(m) if gcd(x,m)==1)


@cache
def brute_sums(n,m):
    return frozenset((x+y)%m for x in range(m) for y in range(m) if x*y%m==n%m)


def factor(n,s):
    disc=s*s-4*n
    if disc<0:return None
    r=isqrt(disc)
    if r*r!=disc or (s-r)%2:return None
    p,q=(s-r)//2,(s+r)//2
    return p if 1<p<q and p*q==n else None


@dataclass
class Scan:
    offsets:set
    collisions:set
    hits:dict
    babies:int
    giants:int
    giant_until_hit:int|None
    earliest_giant:int|None


def check(n,L,M,Q,g,wheel=None):
    if n<=2 or L<0 or M<1 or Q<1:raise ValueError('invalid size or interval')
    if gcd(M,Q)!=1:raise ValueError('the mixed representation requires coprime wheels')
    if wheel is None:
        wheel = M
    if wheel < 1 or M % wheel:
        raise ValueError('the first wheel must be a positive divisor of the stride')
    if gcd(n,wheel*Q)!=1:raise ValueError('unit-sum filters require gcd(N,WQ)=1')
    if gcd(n,g)!=1:raise ValueError('the exponent base must be a unit')
    return wheel


def direct(n,L,M,Q,g=2,wheel=None):
    wheel=check(n,L,M,Q,g,wheel)
    a=origin(n)
    left=brute_sums(n%wheel,wheel);right=brute_sums(n%Q,Q)
    domain={z for z in range(L) if (z+a)%wheel in left and (z+a)%Q in right}
    aliases={z for z in domain if pow(g,n+1-a-z,n)==1}
    hits={z:f for z in aliases if (f:=factor(n,a+z)) is not None}
    return domain,aliases,hits


def split(n,L,M,Q,g=2,centered=False,wheel=None):
    wheel=check(n,L,M,Q,g,wheel)
    a=origin(n)
    start=-(M//2) if centered else 0
    js=[j for j in range(start,start+M) if (a+j*Q)%wheel in admissible(n%wheel,wheel)]
    by=defaultdict(list)
    for j in js:by[pow(g,-j*Q,n)].append(j)
    domain=set();aliases=set();hits={};first=None;first_i=None
    if not js or not L:return Scan(domain,aliases,hits,len(js),0,None,None)
    # This bound uses the actual surviving baby extrema. It is tighter than
    # using the full M-residue interval, without changing any covered offset.
    lo=ceildiv(-max(js)*Q,M);hi=(L-1-min(js)*Q)//M
    giants=[i for i in range(lo,hi+1) if (a+i*M)%Q in admissible(n%Q,Q)]
    giants.sort(key=lambda i:(abs(i),i<0))
    for step,i in enumerate(giants,1):
        for j in js:
            z=i*M+j*Q
            if 0<=z<L:
                assert z not in domain
                domain.add(z)
        key=pow(g,i*M-(n+1-a),n)
        for j in by.get(key,()):
            z=i*M+j*Q
            if 0<=z<L:
                assert z not in aliases
                aliases.add(z)
                if (f:=factor(n,a+z)) is not None:
                    hits[z]=f
                    if first is None:first=step;first_i=i
    return Scan(domain,aliases,hits,len(js),len(giants),first,first_i)


def one_wheel(n,L,W,stride,g):
    """Conventional z=i*stride+j, 0<=j<stride, with stride divisible by W."""
    check(n,L,W,1,g)
    assert stride>0 and stride%W==0
    a=origin(n);by=defaultdict(list)
    for j in range(stride):
        if (a+j)%W in admissible(n%W,W):by[pow(g,-j,n)].append(j)
    collisions=set();hits={}
    for i in range(ceildiv(L,stride)):
        for j in by[pow(g,i*stride-(n+1-a),n)]:
            z=i*stride+j
            if z<L:
                collisions.add(z)
                if (f:=factor(n,a+z)) is not None:hits[z]=f
    return collisions,hits


def fixtures():
    # Includes a zero-length search; every real factor at the excluded right edge
    # and exactly one slot inside; windows spanning multiple M*Q periods.
    ps=(3,5,7,11,13,17,19,23,29,31)
    wheels=((1,1),(1,8),(8,1),(2,3),(3,4),(4,3),(5,8),(8,5),(7,9),(9,8),(8,9),(16,9))
    for p,q in combinations(ps,2):
        n=p*q;z=p+q-origin(n)
        for m,h in wheels:
            if gcd(n,m*h)!=1:continue
            for L in sorted({0,1,2,9,17,z,z+1,z+2,m*h+1}):
                for g in (2,n-1):
                    yield n,L,m,h,g,z,p


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--emit',type=Path,help='optional exhaustive fixture expectations as TSV')
    args=ap.parse_args()
    rows=[];stats=defaultdict(int);examples={}
    for n,L,m,h,g,z,p in fixtures():
        domain,collisions,hits=direct(n,L,m,h,g)
        assert hits==({z:p} if z<L else {})
        assert all(admissible(n%a,a)==brute_sums(n%a,a) for a in (m,h))
        uncent,cent=(split(n,L,m,h,g,x) for x in (False,True))
        for s in (uncent,cent):
            assert (s.offsets,s.collisions,s.hits)==(domain,collisions,hits)
        # The one-wheel and plain comparators can have more aliases; each
        # must recover exactly the same proper factor in the half-open interval.
        one_alias,one_hits=one_wheel(n,L,m,2*m,g)
        assert (one_alias,one_hits)==direct(n,L,m,1,g)[1:] and one_hits==hits
        assert one_wheel(n,L,1,max(1,isqrt(L)),g)==direct(n,L,1,1,g)[1:]
        assert len(uncent.hits)==len(cent.hits) and uncent.babies==cent.babies
        stats['fixtures']+=1
        stats['order2_multiple_collisions']+=g==n-1 and len(collisions)>1
        stats['at_excluded_end']+=z==L
        stats['direct_split']+=bool(hits)
        stats['j_zero']+=any((v*pow(h,-1,m)%m if m>1 else 0)==0 for v in domain)
        stats['j_last']+=m>1 and any(v*pow(h,-1,m)%m==m-1 for v in domain)
        stats['negative_i_at_hit']+=uncent.earliest_giant is not None and uncent.earliest_giant<0
        if hits:
            for key,cond in [('center_visits_fewer',cent.giant_until_hit<uncent.giant_until_hit),
                             ('center_visits_more',cent.giant_until_hit>uncent.giant_until_hit and abs(cent.earliest_giant)>abs(uncent.earliest_giant))]:
                if cond and g==2 and m>1 and h>1 and key not in examples:
                    examples[key]=(n,L,m,h,z,uncent.earliest_giant,cent.earliest_giant,
                                   uncent.giant_until_hit,cent.giant_until_hit)
        if g==2 and m>1 and h>1 and uncent.giants!=cent.giants and 'different_full_visits' not in examples:
            examples['different_full_visits']=(n,L,m,h,uncent.giants,cent.giants)
        if args.emit:
            for i,s in enumerate((uncent,cent)):
                rows.append([f'{n:x}',L,m,h,g,i,len(s.offsets),len(s.collisions),s.babies,s.giants,
                             s.giant_until_hit if s.giant_until_hit is not None else '-',
                             z if hits else '-',f'{p:x}' if hits else '-'])
    assert all(stats[k]>0 for k in ('order2_multiple_collisions','at_excluded_end','j_zero','j_last','negative_i_at_hit'))
    assert len(examples)==3
    # Compare strict divisors W of M, including strides that share a hidden
    # factor with N. Only the filters W and Q and base g require units.
    for n in (15,21,33,35,69,143,323):
        for wheel,M,Q in ((2,10,9),(4,12,5),(3,15,8),(5,10,7),(1,15,8)):
            if gcd(n,wheel*Q)!=1:
                continue
            for L in (0,1,13,2*M*Q+1):
                for g in (2,n-1):
                    expected=direct(n,L,M,Q,g,wheel)
                    for centered in (False,True):
                        result=split(n,L,M,Q,g,centered,wheel)
                        assert (result.offsets,result.collisions,result.hits)==expected
                    stats['strict_divisor_fixtures']+=1
    for wheel in (0,3,8):
        try:
            split(143,32,4,5,wheel=wheel)
        except ValueError:
            pass
        else:
            raise AssertionError(('invalid wheel accepted',wheel))
    for bad in ((15,32,4,2,2),(15,32,3,4,2),(15,32,1,4,5),(15,-1,4,1,2)):
        for fn in (direct,split):
            try:fn(*bad)
            except ValueError:pass
            else:raise AssertionError(('invalid parameters accepted',bad))
    # Over even moduli the discriminant being a square can be only a weak filter.
    assert 2 not in brute_sums(15,8) and (2*2-4*15)%8 in {r*r%8 for r in range(8)}
    print(dict(stats))
    for key,data in examples.items():print(key,*data)
    if args.emit:
        with args.emit.open('x') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow('n_hex L M Q base centered admitted collisions babies giants giant_until_hit true_offset factor_hex'.split())
            w.writerows(rows)


if __name__=='__main__':main()
