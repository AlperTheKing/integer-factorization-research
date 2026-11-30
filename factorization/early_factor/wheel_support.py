"""Exact fixed-roster residual-order support for the nearest-root TIFA wheel."""
from array import array
import csv
from hashlib import sha256
import json
from math import gcd,isqrt
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
UP=Path("/private/tmp/tifa104-release052-study/stock052/tifa_factor-0.5.2/lib/utils/src")
PLAN=UP/"mont_ecm.c"; FOREST=UP/"ecm_schedule.c"

def sieve(upper):
    flags=bytearray([1])*(upper+1)
    flags[:2]=b"\0\0"
    for p in range(2,isqrt(upper)+1):
        if flags[p]:
            flags[p*p::p]=bytes((upper-p*p)//p+1)
    return flags

def census(input_bound,flags):
    b2=input_bound*50
    wheel=2310 if input_bound>=1155 and b2-input_bound>=50*2310 else 210
    b1=max(input_bound,wheel//2)
    h=wheel//2
    upper=b2+wheel
    present=bytearray(upper+1)
    by_prime=array("I",[0])*(upper+1)
    rows=[];primes=0
    for q in range(b1+1,b2+1):
        if not flags[q]:continue
        primes+=1
        for v in range(q,upper+1,q):
            assert not by_prime[v] or by_prime[v]==q
            by_prime[v]=q
        m=(q+h)//wheel;j=abs(q-m*wheel)
        assert m>=1 and 0<j<h and gcd(j,wheel)==1
        lo,hi=m*wheel-j,m*wheel+j
        assert present[lo]==present[hi] and q in (lo,hi)
        if not present[lo]:
            rows.append((lo,hi));present[lo]=present[hi]=1
    top=max(hi for lo,hi in rows)
    first=11 if wheel==210 else 13
    # All represented degrees are odd and coprime to the wheel. A strict
    # multiple therefore has multiplier at least its first coprime prime.
    fmax=present.copy()
    for lo,hi in rows:
        for v in (lo,hi):
            if first*v<=top and any(present[first*v:top+1:2*v]):
                fmax[v]=0
    keep=[(lo,hi) for lo,hi in rows if fmax[lo] or fmax[hi]]
    preserved=bytearray(upper+1)
    for lo,hi in keep:preserved[lo]=preserved[hi]=1
    dropped=[(lo,hi) for lo,hi in rows if not preserved[lo]]
    certificates=[]
    for lo,hi in dropped:
        cover=[next(w for w in range(first*v,top+1,2*v) if preserved[w]) for v in (lo,hi)]
        assert all(y>x and y%x==0 for x,y in zip((lo,hi),cover))
        certificates.append((lo,hi,*cover))
    # Compare a concrete prime-only deletion on the exact same permissible rows.
    terms=[tuple(sorted({q for q in (by_prime[lo],by_prime[hi]) if q})) for lo,hi in rows]
    support=array("I",[0])*(b2+1)
    for arr in terms:
        assert 1<=len(arr)<=2
        for q in arr:support[q]+=1
    def strip(perm):
        counts=support[:]
        blocked=0
        for i in perm:
            if all(counts[q]>=2 for q in terms[i]):
                for q in terms[i]:counts[q]-=1
            else:blocked+=1
        assert all(counts[q]>=1 for q in range(b1+1,b2+1) if flags[q])
        return blocked
    prime_keep=min(strip(range(len(rows))),strip(reversed(range(len(rows)))))
    mandatory={i for i,terms_ in enumerate(terms) if any(support[q]==1 for q in terms_)}
    covered={q for i in mandatory for q in terms[i]}
    prime_lower=len(mandatory)+(primes-len(covered)+1)//2
    assert prime_lower==prime_keep
    return (dict(requested_B1=input_bound,effective_B1=b1,B2=b2,D=wheel,primes=primes,
                 original_rows=len(rows),largest_degree=top,immediately_forced_rows=sum(hi*first>top for lo,hi in rows),
                 maximal_degrees=sum(fmax),exact_minimum_rows=len(keep),removable_rows=len(dropped),
                 removable_fraction=len(dropped)/len(rows),prime_only_lower_bound=prime_lower,
                 prime_only_greedy_rows=prime_keep,prime_only_removable_rows=len(rows)-prime_keep),
            certificates)

def save(path,fields,rows):
    with path.open("w") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n");w.writerow(fields);w.writerows(rows)

def check_pm1(flags, certified):
    degree_pairs = set()
    for q in range(316, 15751):
        if flags[q]:
            center = ((q + 105) // 210) * 210
            degree_pairs.add(tuple(sorted((q, 2 * center - q))))
    dropped = {(lo, hi) for bound, lo, hi, _, _ in certified if bound == 315}
    retained = degree_pairs - dropped
    def order_support(rows):
        orders = set()
        for pair in rows:
            for degree in pair:
                for i in range(1, isqrt(degree) + 1):
                    if degree % i == 0:
                        orders.update((i, degree // i))
        return orders
    possible_orders = order_support(degree_pairs)
    assert possible_orders == order_support(retained)

    # Multiplicity witness for the row product, with a supplied residual element.
    p, z, order = 13711, 5992, 457
    n = p * p
    assert flags[p] and flags[order] and z % p != 1 and pow(z, order, p) == 1
    assert pow(z, order, n) != 1
    def product_gcd(rows):
        product = 1
        for lo, hi in rows:
            term = (pow(z, lo, n) - 1) * (pow(z, hi, n) - 1)
            product = product * term % n
        return gcd(product, n)
    assert product_gcd(degree_pairs) == n and product_gcd(retained) == p
    return dict(distinct_orders=len(possible_orders), p=p, residual_element=z,
                order_mod_p=order, modulus=n, original_product_gcd=n,
                retained_product_gcd=p)

def main():
    src=FOREST.read_text()
    levels=src[src.index("} levels[] = {"):src.index("#define NLEVELS")]
    bounds=[int(v) for bits,v in re.findall(r"\{\s*(\d+),\s*(\d+),",levels) if int(bits)<=60]
    pm=int(re.search(r"#define PM1_B1 (\d+)",src)[1]);assert pm==315
    assert "levels[s->nlevels].b1" in src and "50 * levels[s->nlevels].b1" in src
    plan=PLAN.read_text()
    for pattern in ["(b2 - b1 >= 50 * 2310)", "(b1 >= 2310 / 2)", "b1 = d / 2",
                    "q + plan->d / 2","prime_iter_init(&it, plan->b1 + 1, plan->b2)"]:
        assert pattern in plan,pattern
    source=[50,100,200,400,800,1600,3200,6400,12800,25600]
    assert bounds==source and pm not in bounds
    limits=sorted([pm,*bounds])
    flags=sieve(max(limits)*50+2310)
    results=[];witnesses=[]
    for bound in limits:
        row,cert=census(bound,flags);results.append(row)
        witnesses.extend((bound,*c) for c in cert)
    save(HERE/"wheel_counts.tsv",results[0].keys(),[r.values() for r in results])
    save(HERE/"wheel_dropped.tsv",("requested_B1","lo","hi","retained_multiple_lo","retained_multiple_hi"),witnesses)
    receipt=dict(plans=len(results),constructive_deletions=len(witnesses),
                 independent_pm1_check=check_pm1(flags,witnesses),
                 sha256={str(p):sha256(p.read_bytes()).hexdigest() for p in
                    [PLAN,FOREST,Path(__file__),HERE/"wheel_counts.tsv",HERE/"wheel_dropped.tsv"]})
    (HERE/"wheel_audit.json").write_text(json.dumps(receipt,indent=2)+"\n")

if __name__=="__main__":main()
