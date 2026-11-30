"""Exact conjugate-point collision test, constructed example and necessary-condition census."""
import argparse
import csv
from collections import defaultdict
from fractions import Fraction as Rat
from functools import lru_cache
from itertools import combinations
from math import gcd, isqrt, prod
from pathlib import Path

HERE = Path(__file__).resolve().parent


@lru_cache(None)
def squareclass(z):
    square = 1
    d = abs(z)
    k = 2
    while k*k <= d:
        while d % (k*k) == 0:
            d //= k*k
            square *= k
        k = 3 if k == 2 else k + 2
    return d if z >= 0 else -d, square


def multiples(t, count):
    """Store (x,c) for each multiple of (t,Y) with Y²=f(t), so its y is cY."""
    f = t**3 - t + 1
    x0, c0 = Rat(t), Rat(1)
    current = (x0,c0)
    result = [current]
    for _ in range(1,count):
        if current is None:
            current = (x0,c0)
        else:
            x,c = current
            if x == x0 and c == -c0:
                current = None
            else:
                h = (3*x*x-1)/(2*c*f) if x == x0 else (c-c0)/(x-x0)
                xx = h*h*f - x - x0
                current = xx, h*(x-xx)-c
                assert current[1]**2*f == xx**3-xx+1
        result.append(current)
    return result


def mod(q,n):
    return q.numerator * pow(q.denominator,-1,n) % n


def witness():
    n, k, u, d, s, t, h = 63143, 6, 625, 7, 41, 2, 1
    assert u*u-k*n == d*s*s and t**3-t+1 == d*h*h
    r = u*pow(s,-1,n)%n
    x0,y0 = multiples(0,3)[-1]
    x1,c1 = multiples(t,3)[-1]
    assert (x0,y0) == (56,419) and (x1,c1) == (Rat(-2582,2209),Rat(29677,103823))
    assert gcd(y0.numerator*(c1.numerator*c1.denominator)*s*h*23,n)==1
    assert (x1-x0).numerator == -2*n and mod(x1,n)==mod(x0,n)==56
    y = mod(c1,n)*h*r%n
    return dict(n=n,row_root=u,multiplier=k,square_part=s,squareclass=d,elliptic_x=t,
                sqrt_d_mod_n=r,x3=mod(x1,n),y3_p=mod(y0,n),y3_q=y,
                gcd_minus=gcd(y-mod(y0,n),n),gcd_plus=gcd(y+mod(y0,n),n))


def broad_gate(inputs, xmax, scalar_max):
    """Grant all t, whether or not a sieve row provides the root. Count pairwise opportunities."""
    with inputs.open() as f:
        cases=[int(row['n_hex'],16) for row in csv.DictReader(f,delimiter='\t')]
    assert len(cases)==len(set(cases))==132
    composite=prod(cases)
    reference = multiples(0,scalar_max)
    counts = defaultdict(int)
    touched=set()
    for t in range(2,xmax+1):
        f=t**3-t+1
        if isqrt(f)**2 == f:
            counts['rational_starts']+=1
            continue
        for endpoint in multiples(t,scalar_max):
            if endpoint is None:continue
            x,c=endpoint
            for base in reference:
                if base is None:continue
                b,y=base
                difference=b-x
                assert difference
                counts['pairs']+=1
                common=gcd(difference.numerator,composite)
                if common==1:continue
                for n in cases:
                    g=gcd(common,n)
                    # Invertible affine denominators and two distinct signs.
                    if gcd(x.denominator*b.denominator*c.numerator*c.denominator*f*
                           y.numerator*y.denominator*46,n)!=1 or g==1:continue
                    key='full_x_collision' if g==n else 'proper_x_gcd'
                    counts[key]+=1
                    touched.add(n)
    return dict(inputs=len(cases),t_low=2,t_high=xmax,scalar_low=1,scalar_high=scalar_max,
                excluded_rational_starts=counts['rational_starts'],pairs_per_input=counts['pairs'],
                complete_pairs=len(cases)*counts['pairs'],proper_x_gcd_pairs=counts['proper_x_gcd'],
                saturated_x_pairs=counts['full_x_collision'],touched_inputs=len(touched))


def small_census():
    """Blind arithmetic on products of primes in [53,353], with their labels used only for verification."""
    primes=[p for p in range(53,354) if all(p%i for i in range(2,isqrt(p)+1))]
    by_d=defaultdict(list)
    P=multiples(0,3)[-1]
    for t in range(2,65):
        d,h=squareclass(t**3-t+1)
        if d==1:continue
        x,c=multiples(t,3)[-1]
        by_d[d].append((t,h,x,c))
    records=[]
    for p,q in combinations(primes,2):
        n=p*q
        matched=set()
        all_x,matched_x,directional=False,False,False
        events=0
        for d,starts in by_d.items():
            for _,h,x,c in starts:
                if gcd(46*d*h*x.denominator*c.numerator*c.denominator*419,n)!=1:continue
                g=gcd((P[0]-x).numerator,n)
                if 1<g<n:all_x=True
        for k in (1,2,3,5,6,7):
            start=isqrt(k*n)+1
            for u in range(start,start+32):
                d,s=squareclass(u*u-k*n)
                if d not in by_d or gcd(u*s*d,n)!=1:continue
                r=u*pow(s,-1,n)%n
                for t,h,x,c in by_d[d]:
                    if gcd(46*d*h*x.denominator*c.numerator*c.denominator*419,n)!=1:continue
                    matched.add((k,u,t))
                    g=gcd((P[0]-x).numerator,n)
                    if 1<g<n:matched_x=True
                    if g!=n:continue
                    Y=mod(c,n)*h*r%n
                    h1,h2=gcd(Y-419,n),gcd(Y+419,n)
                    if 1<h1<n:
                        assert {h1,h2}=={p,q}
                        directional=True
                        events+=1
        records.append((len(matched),all_x,matched_x,directional,events))
    return dict(inputs=len(records),attached_rows=sum(r[0] for r in records),
                inputs_with_rows=sum(r[0]>0 for r in records),unrestricted_x_inputs=sum(r[1] for r in records),
                attached_x_inputs=sum(r[2] for r in records),sign_splits=sum(r[3] for r in records),
                signed_row_events=sum(r[4] for r in records),extra_vs_attached_x=sum(r[3] and not r[2] for r in records),
                extra_vs_unrestricted_x=sum(r[3] and not r[1] for r in records))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=HERE.parent.parent/'reference104/matched_new-inputs.tsv')
    parser.add_argument('--output',type=Path)
    a=parser.parse_args()
    import json
    result=dict(witness=witness(),small=small_census(),wide=broad_gate(a.inputs,256,12))
    body=json.dumps(result,indent=2)+'\n'
    if a.output:a.output.write_text(body)
    else:print(body,end='')


if __name__=='__main__':main()
