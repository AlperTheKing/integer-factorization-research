"""Exact minimum promotion with fixed signed rows and order coverage through 2112."""
from collections import Counter
from functools import reduce
from heapq import heappop,heappush
from math import gcd,prod,isqrt
import json
from primitive_math import HERE,U,packed,prime,max_power

def undominated(values):
    result=[]
    for k in sorted(set(values)):
        if not any(k%d==0 for d in result):result.append(k)
    return tuple(result)

def minimum(rows,incumbent):
    degrees=sorted({v for i,j in rows for v in (abs(65*i-j),65*i+j)})
    base=1; forces={}
    primes=[p for p in range(2,U+1) if prime(p)]
    for p in primes:
        need=max_power(p,U)
        have=max(gcd(need,v) for v in degrees)
        factor=need//have
        if factor>1:forces[p]=factor;base*=factor
    assert all(any(incumbent*a%t==0 for a in degrees) for t in range(1,U+1))
    assert incumbent%base==0
    limit=incumbent//base
    clauses={}
    for t in range(1,U+1):
        residual=undominated(t//gcd(t,base*v) for v in degrees)
        if residual!=(1,):clauses.setdefault(residual,t)
    # If satisfying clause A always satisfies clause B, B need not be searched.
    keep={s:t for s,t in clauses.items() if not any(
        a!=s and all(any(x%d==0 for d in s) for x in a) for a in clauses)}
    heap=[1];seen={1};explored=0
    while heap:
        m=heappop(heap)
        explored+=1
        unsatisfied=[c for c in keep if not any(m%r==0 for r in c)]
        if not unsatisfied:
            best=base*m
            assert all(any(best*v%t==0 for v in degrees) for t in range(1,U+1))
            return dict(base=base,forced_prime_powers=forces,upper=incumbent,
                        initially_unsatisfied=len(clauses),nonredundant=len(keep),
                        visited=explored,queued=len(seen),multiple=m,minimum=best,bits=best.bit_length(),
                        clause_witnesses=[dict(t=t,allowed=list(s)) for s,t in sorted(keep.items())])
        groups=[undominated(r//gcd(r,m) for r in c) for c in unsatisfied]
        choices=min(groups,key=lambda z:(sum(m*r<=limit for r in z),-min(z),len(z),z))
        for r in choices:
            child=m*r
            if child<=limit and child not in seen:
                seen.add(child);heappush(heap,child)
    raise AssertionError("proved feasible upper bound must be reached")

def main():
    small,_,simple,opt,*_=packed()
    E0=small//prod(p for p in range(2,isqrt(U)+1) if prime(p))
    rows=sorted(opt+[(0,1)])
    upper=13*E0
    out={"paired201":minimum(rows,upper),"direct255":minimum(simple,130*E0)}
    (HERE/"primitive_math_degree.json").write_text(json.dumps(out,indent=2)+"\n")
    for name,r in out.items():
        print(name,r["minimum"],r["bits"],r["visited"],r["nonredundant"],flush=True)

if __name__=="__main__":main()
