"""Decode full-only schedule hits on public labels with independent affine group operations."""
import csv
import gzip
import math
from pathlib import Path

here=Path(__file__).resolve().parent
mask=(1<<64)-1
gamma=0x9e3779b97f4a7c15

def samples(n,k):
    s=n ^ 0x72658310ea942db7 ^ (k*gamma & mask)
    while True:
        xy=[]
        while len(xy)<2:
            s=(s+gamma)&mask
            w=((s^(s>>30))*0xbf58476d1ce4e5b9)&mask
            w=((w^(w>>27))*0x94d049bb133111eb)&mask
            w^=w>>31
            if w>=((1<<64)%n):
                xy.append(w%n)
        x,y=xy
        b=(y*y-x**3)%n
        if b!=0:
            assert math.gcd(b,n)==1
            return x,y,b

def plus(u,v,p):
    if u is None:return v
    if v is None:return u
    x,y=u
    s,t=v
    if x==s and (t+y)%p==0:return None
    num,den=(3*x*x,2*y) if u==v else (t-y,s-x)
    slope=num*pow(den,-1,p)%p
    w=(slope*slope-x-s)%p
    return w,(slope*(x-w)-y)%p

def times(q,j,p):
    r=None
    while j:
        if j&1:r=plus(r,q,p)
        q=plus(q,q,p)
        j>>=1
    return r

def exact_order(q,m,p):
    assert times(q,m,p) is None
    h=m
    primes=[]
    d=2
    while d*d<=m:
        if m%d==0:
            primes.append(d)
            while m%d==0:m//=d
        d+=1
    if m>1:primes.append(m)
    for d in primes:
        while h%d==0 and times(q,h//d,p) is None:h//=d
    return h

print("panel\tK\tn\tcurve\tdivisor\tp_mod_3\tresidual_order\twitnesses\tfirst_a\tfirst_b")
for panel in ("primary","confirmation"):
    with gzip.open(here/f"{panel}_audit.tsv.gz","rt") as f:
        for row in csv.DictReader(f,delimiter="\t"):
            n,k=int(row["n"]),int(row["curve"])
            for K in (24,48):
                if row[f"full{K}"]=="-" or row[f"sparse{K}"]!="-":continue
                stage,p=row[f"full{K}"].split("/")
                assert stage=="comparison"
                p=int(p)
                x,y,_=samples(n,k-1)
                q=times((x%p,y%p),math.lcm(*range(1,48)),p)
                assert q is not None
                points=[times(q,i,p) for i in range(K+1)]
                abscissas=[u and pow(u[0],3,p) for u in points]
                matches=[(a,b) for a in range(2,K+1) for b in range(1,a) if abscissas[a]==abscissas[b]]
                assert matches
                a,b=matches[0]
                choices=[m for m in [a**3-b**3,a**3+b**3] if times(q,m,p) is None]
                assert choices
                h=exact_order(q,choices[0],p)
                is_prime=h>=2 and all(h%i for i in range(2,math.isqrt(h)+1))
                if p%3==1 and is_prime and h>47:
                    # A true nontrivial cube rotation in a prime-order line forces invariance.
                    # Here a small ordinary match with different signs would itself require h<=2*K.
                    omega=next((pow(g,(p-1)//3,p) for g in range(2,p) if pow(g,(p-1)//3,p)!=1))
                    assert (q[0]*omega%p,q[1]) not in (times(q,i,p) for i in range(h))
                print(panel,K,n,k,p,p%3,h,len(matches),a,b,sep="\t")
