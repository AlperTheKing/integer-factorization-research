"""Construct the fixed bounded-image wheels and check their group arithmetic independently."""
from collections import Counter
import csv
import gzip
from math import gcd, isqrt, prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BOUND = (1 << 20) - 1
SMALL_BOUND = (1 << 17) - 1
PRIMES = tuple(p for p in range(2, 1022) if all(p % d for d in range(2,isqrt(p)+1)))
FILTERS = tuple(p for p in range(3, 4094, 2) if all(p % d for d in range(3,isqrt(p)+1,2)))
MAX_CLASSES = 192
MAX_STEPS = 400
MAX_MODULUS = (1 << 31) - 1


def cardinality(p, a, e):
    if p == 2 and a >= 3:
        m = 2**(a-2)
        return 2//gcd(2,e)*(m//gcd(m,e))
    m = (p-1)*p**(a-1)
    return m//gcd(m,e)


def best_wheel(e, size):
    # Keep the largest modulus for each image size under the fixed word cap.
    states = {1:(1,())}
    for p in PRIMES:
        choices = []
        a, pp = 1, p
        while pp <= 2048:
            h = cardinality(p,a,e)
            if h <= MAX_CLASSES and (h == 1 or (pp-pp//p)//h >= 2):
                choices.append((pp,h))
            a += 1
            pp *= p
        updated = states.copy()
        for h, (m, factors) in states.items():
            if m >= size:
                continue
            for pp, hh in choices:
                hm, mm = h*hh, m*pp
                if hm <= MAX_CLASSES and mm <= MAX_MODULUS and mm > updated.get(hm,(0,None))[0]:
                    updated[hm] = (mm, factors+((p,pp),))
        states=updated
    return min(((h*((size+m-1)//m),h,m,factors) for h,(m,factors) in states.items()),
               key=lambda row:(row[0],row[1],-row[2]))


def policies():
    selected = []
    for e in range(2, 97):
        # Once a full-range wheel for a divisor has been kept, it covers all these inputs.
        if any(e % d == 0 and size == BOUND for d,size,*_ in selected):
            continue
        for size in (BOUND, SMALL_BOUND):
            if any(e % d == 0 and prevsize >= size for d,prevsize,*_ in selected):
                continue
            steps, h, m, factors=best_wheel(e,size)
            if steps > MAX_STEPS:
                continue
            bad={p for p,_ in factors}
            # Compare cosets at up to three independent primes, chosen by local index.
            filters=sorted((p for p in FILTERS if p not in bad and gcd(p-1,e)>=3),
                           key=lambda p:(-gcd(p-1,e),p))[:3]
            selected.append((e,size,steps,h,m,factors,filters))
            break
    return sorted(selected,key=lambda v:(v[2],v[3],v[0]))


def universal(k):
    if k%2: return 2
    result=4*(k&-k)
    for p in PRIMES[1:]:
        if p-1>k:break
        if k%(p-1)==0:
            result *= p
            j=k
            while j%p==0:
                result *= p
                j//=p
    return result


def historical(spec):
    out=Counter()
    for phase in ("first","repeat","route1","route2"):
        with gzip.open(HERE / f"{phase}_inputs.tsv.gz","rt") as f:
            for r in csv.DictReader(f,delimiter="\t"):
                if r["role"]!="formal" or r["family"]!="long-exponent-mismatch": continue
                parts=[(int(s.split("^")[0],16),int(s.split("^")[1])) for s in r["factors"].split(",")]
                s, ex=max(parts,key=lambda pe:pe[1]); k=ex-1; n=int(r["n_hex"],16)
                assert n==s*prod(p for p,_ in parts)**k
                cert = s<universal(k) or s*s<universal(2*k)
                image = any(k % d == 0 and s <= size for d,size,*_ in spec)
                out[k,"total"]+=1;out[k,"basic"]+=int(cert);out[k,"wheel"]+=int(image)
    return out


def group_check(spec):
    from itertools import product
    counts = Counter()
    # Small exhaustive check of single-residue reconstruction, including nonunit s.
    for e in range(2,13):
        for t in (1,2):
            m = universal(t*e)
            for b in range(2,36):
                if gcd(b,m)!=1:
                    continue
                for s in range(2, min(30, m)):
                    if s**t >= m:
                        continue
                    assert pow(s*b**e,t,m)==s**t
                    counts["single"]+=1
    # Check every small residue directly against the set of all unit roots.
    for m in range(2,60):
        units=[b for b in range(1,m) if gcd(b,m)==1]
        for e in range(2,9):
            for n in units:
                wheel={n * pow(b,e,m) % m for b in units}
                for s in units:
                    soluble=any((s*pow(b,e,m))%m==n for b in units)
                    assert (s in wheel)==soluble
                    counts["small_coset"]+=1
    # Independent CRT reconstruction using Python modular inverses and the full CRT sum.
    for e,S,steps,h,m,factors,filters in spec:
        local=[]
        for p,pp in factors:
            local.append({pow(x,e,pp) for x in range(1,pp) if gcd(x,pp)==1})
        terms=[(m//pp)*pow(m//pp,-1,pp) for p,pp in factors]
        image={sum(c*t for c,t in zip(coords,terms))%m for coords in product(*local)}
        assert len(image)==h and all(gcd(x,m)==1 for x in image)
        assert h*((S+m-1)//m)==steps <= MAX_STEPS
        for b in (1,2,3,17,53,4099,65537):
            if gcd(b,m)!=1:continue
            for s in (2,17,65521,S,S-1):
                if s<2 or gcd(s,m)!=1:continue
                n=s*b**e
                unit = s*pow(n,-1,m)%m
                assert unit in image and n*unit%m==s%m
                for q in filters:
                    if n%q:
                        r=(q-1)//gcd(q-1,e)
                        assert pow(s,r,q)==pow(n,r,q)
                counts["plan_positive"]+=1
        counts["plans"]+=1
    assert counts["plans"]==42 and sum(r[2] for r in spec)==6032
    return dict(counts)


if __name__ == "__main__":
    spec=policies()
    if "--check" in sys.argv:
        print(group_check(spec))
        print("archive", sorted(historical(spec).items()))
    elif "--rust" in sys.argv:
        print("const PLANS: &[Spec] = &[")
        for e,S,steps,h,m,factors,filters in spec:
            powers=', '.join(f'({p}, {pp})' for p,pp in factors)
            tests=', '.join(map(str,filters))
            print(f"    Spec {{ degree: {e}, bound: {S}, powers: &[{powers}], filters: &[{tests}] }},")
        print("];")
    else:
        for e,S,steps,h,m,factors,filters in spec:
            print(e,S,steps,h,m,factors,filters)
        print("budgets",sum(r[2] for r in spec),len(spec))
        print("archive",sorted(historical(spec).items()))
