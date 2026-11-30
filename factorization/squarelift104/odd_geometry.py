"""Size bounds for a proper gcd from one pair of odd integer powers."""
import collections
import csv
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def least_gap(delta, degree):
    """Minimum t**degree - s**degree for signed integers t-s = delta > 0."""
    if delta <= 0 or degree < 3 or degree % 2 == 0:
        raise ValueError('expected a positive gap and odd degree >=3')
    lo, hi = delta//2, (delta+1)//2
    return lo**degree + hi**degree


def required_separation(p, q, degree):
    # degree is prime in this classification. If local d-th roots are all 1,
    # that prime necessarily divides the integer difference.
    forced = [r for r in (p,q) if (r-1)%degree != 0]
    if len(forced) == 2: return None
    return forced[0] if forced else min(p,q)


def ceildiv(a,b):
    return (a+b-1)//b


def check_small():
    verified = 0
    factors = (3,5,7,11,13,17,19,23,29,31)
    for d in (3,5,7):
        for delta in range(1,101):
            seq = [(s+delta)**d-s**d for s in range(-150,151)]
            assert min(seq) == least_gap(delta,d)
            assert 2**(d-1)*min(seq) >= delta**d
        for j,p in enumerate(factors):
            for q in factors[j+1:]:
                n=p*q
                for s in range(-20,21):
                    for t in range(s+1,24):
                        diff=t**d-s**d
                        if diff % n or math.gcd(s*t,n)!=1: continue
                        if 1<math.gcd(t-s,n)<n:
                            bound=required_separation(p,q,d)
                            assert bound is not None and t-s>=bound
                            assert diff//n >= ceildiv(least_gap(bound,d),n)
                            verified += 1
    if verified==0: raise ArithmeticError('control did not find any proper gcd')
    return verified


def main():
    if sys.argv[1:] == ['--check']:
        print('small proper-gcd witnesses checked',check_small())
        return
    if sys.argv[1:]: raise SystemExit('usage: odd_geometry.py [--check]')
    with (HERE.parent/'tifa104/root_product-inputs.tsv').open() as f:
        inputs=list(csv.DictReader(f,delimiter='\t'))
    out=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    out.writerow('degree bits inputs no_unit_split input_only_min_abs_k label_assisted_min_abs_k'.split())
    for d in (3,5,7):
        buckets=collections.defaultdict(list)
        for row in inputs:
            p,q,n=(int(row[k],16) for k in ('p_hex','q_hex','n_hex'))
            assert p*q==n and p<q<=4*p and min(p,q)>d
            r = math.isqrt(n)//2 + 1
            r += (r%2==0)
            required = required_separation(p,q,d)
            candidate = (ceildiv(least_gap(r,d),n),None if required is None else ceildiv(least_gap(required,d),n))
            buckets[n.bit_length()].append(candidate)
            buckets['all'].append(candidate)
        for bits,vals in buckets.items():
            local=[b for _,b in vals if b is not None]
            out.writerow([d,bits,len(vals),len(vals)-len(local),min(a for a,_ in vals),min(local,default='inf')])


if __name__=='__main__':
    main()
