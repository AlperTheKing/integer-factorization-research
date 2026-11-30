"""An independent finite-field/Lucas check and a proper split beyond the interval."""
from collections import Counter
from hashlib import sha256
from fractions import Fraction
from itertools import product
from math import gcd,isqrt,lcm,prod
from pathlib import Path
import json

import math_coverage as m

def prime(n):
    return n>=2 and all(n%d for d in range(2,isqrt(n)+1))

def simple_factors(n):
    f=[]
    p=2
    while p*p<=n:
        e=0
        while n%p==0:n//=p;e+=1
        if e:f.append((p,e))
        p+=1
    if n>1:f.append((n,1))
    return f

class Factor:
    factors=staticmethod(simple_factors)

def field_mul(a,b,dis,p):
    return ((a[0]*b[0]+dis*a[1]*b[1])%p,(a[0]*b[1]+a[1]*b[0])%p)

def field_pow(a,k,dis,p):
    v=(1,0)
    while k:
        if k&1:v=field_mul(v,a,dis,p)
        a=field_mul(a,a,dis,p); k//=2
    return v

def actual_law(p,sign,stride):
    if sign==1:
        points=[(a,0) for a in range(1,p)]
        dis=0
    else:
        dis=next(d for d in range(2,p) if pow(d,(p-1)//2,p)==p-1)
        points=[(x,y) for x,y in product(range(p),repeat=2) if (x*x-dis*y*y)%p==1]
    assert len(points)==p-sign
    cnt=Counter()
    for P in points:
        z=field_pow(P,m.M,dis,p)
        local=[]
        for i,j in m.PAIRS:
            a=field_pow(z,i*stride,dis,p); b=field_pow(z,j,dis,p)
            if sign==1:equal=a[0]==b[0] or a[0]*b[0]%p==1
            else:equal=a[0]==b[0]
            local.append(equal)
        mask=sum((1<<pos) for pos,yes in enumerate(local) if yes)
        cnt[mask]+=1
    return cnt

def check_small():
    # Small bounds keep both successes and misses represented in the exact finite-field check.
    old=m.M,m.PAIRS
    m.M=6
    m.PAIRS=[(0,1),(0,2)]+[(i,j) for i in range(1,3) for j in range(3)]
    checked=products=both=trivial=0
    try:
        for p,q in ((7,11),(13,19),(17,31),(29,37),(43,47)):
            for stride in (5,p*q):
                for a,b in product((1,-1),repeat=2):
                    left,right=actual_law(p,a,stride),actual_law(q,b,stride)
                    lhs=m.law(Factor,p,a,stride);rhs=m.law(Factor,q,b,stride)
                    for target,mu in ((lhs,left),(rhs,right)):
                        h,_,exact=target
                        assert {s:Fraction(w,h) for s,w in exact.items()}=={s:Fraction(w,sum(mu.values())) for s,w in mu.items()}
                    hits=sum(c*d for s,c in left.items() for t,d in right.items() if s!=t)
                    denom=sum(left.values())*sum(right.values())
                    assert m.random_split([lhs,rhs])==Fraction(hits,denom)
                    both+=hits
                    trivial+=denom-hits
                    products+=denom;checked+=1
    finally:m.M,m.PAIRS=old
    return dict(settings=checked,point_pairs=products,proper=both,no_proper=trivial)

def main():
    p,q,ell=4259,10668421,2129
    n=p*q
    assert all(prime(x) for x in (p,q,ell)) and n==45436805039 and p==2*ell+1 and q%ell==2
    z=pow(2,m.M,p)
    assert z!=1 and pow(z,ell,p)==1
    answer={}
    for arm in m.ARMS:
        diffs,divisors,g=m.direct(n,arm,"base2")
        answer[arm]=dict(stride=m.stride(arm,n),batch_gcd=g,
                         proper_individual=sorted(divisors),first_winning=next((
                             dict(i=i,j=j,residue=v,gcd=gcd(v,n)) for (i,j),v in zip(m.PAIRS,diffs)
                             if 1<gcd(v,n)<n),None))
    assert answer["operand"]["batch_gcd"]==p and answer["operand"]["first_winning"]["j"]==2
    assert answer["interval"]["batch_gcd"]==answer["width"]["batch_gcd"]==1
    # Larger synthetic example lies inside the production width guard.
    ell2=73786976294838207473
    p2,q2=2*ell2+1,75*ell2+2
    n2=p2*q2
    cert=m.Pari(m.PARI_LIB)
    try:
        for v in (ell2,p2,q2):
            assert cert.factors(v)==[(v,1)] and v in cert.proved
    finally:cert.lib.pari_close()
    native={a:m.direct(n2,a,"base2") for a in m.ARMS}
    assert native["operand"][1]=={p2} and native["operand"][2]==p2
    assert native["interval"][1]==native["width"][1]==set()
    assert 128<=n2.bit_length()<=256
    native_witness=dict(n_hex=f"{n2:x}",bits=n2.bit_length(),p=p2,q=q2,ell=ell2,
                        proper={a:sorted(native[a][1]) for a in m.ARMS})
    f=m.HERE/"math_witness.json"
    f.write_text(json.dumps(dict(n=n,p=p,q=q,order_after_M=ell,arms=answer,
                                 native_width=native_witness,independent_finite_check=check_small()),indent=2)+"\n")
    print(f.read_text())

if __name__=="__main__":main()
