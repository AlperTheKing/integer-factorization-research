"""Exact cyclic order signatures and checked direct trace comparisons."""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from functools import cache
import gzip
import hashlib
from itertools import product
import json
from math import gcd, isqrt, lcm, prod
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
SELECT=HERE.parent/"siqs_selection"
STAGES=HERE.parent/"siqs_stages"
sys.path.insert(0,str(HERE.parent/"allrelations104"))
from trace_check_atoms import Pari
PARI_LIB=Path("/private/tmp/asal-cm-build/pari/lib/libpari.dylib")
B=256
K=32
M=lcm(*range(1,B+1))
PAIRS=[(0,j) for j in range(1,K+1)] + [(i,j) for i in range(1,K+1) for j in range(K+1)]
ARMS=("operand","width","interval")
SEEDS=("base2","trace3")

def records(path):
    opener=gzip.open if path.suffix==".gz" else open
    with opener(path,"rt") as f: return list(csv.DictReader(f,delimiter="\t"))

def write(name,rows):
    with (HERE/name).open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
        w.writeheader();w.writerows(rows)

def stride(arm,n):
    if arm=="operand":return n
    if arm=="interval":return 2*K+1
    if arm=="width":return isqrt(1<<(2*n.bit_length()-1))|1
    raise ValueError(arm)

def trace(e,t,n):
    a,b=2,t
    for digit in bin(e)[2:]:
        both=(a*b-t)%n
        if digit=="1": a,b=both,(b*b-2)%n
        else: a,b=(a*a-2)%n,both
    return a%n

def trace_grid(t,n):
    out=[2,t]
    while len(out)<=K:out.append((t*out[-1]-out[-2])%n)
    return out

def direct(n,arm,seed):
    if seed=="base2":
        z=pow(2,M,n); t=(z+pow(z,-1,n))%n
    else:t=trace(M,3,n)
    s=stride(arm,n)
    baby=trace_grid(t,n);giant=trace_grid(trace(s,t,n),n)
    diffs=[(giant[i]-baby[j])%n for i,j in PAIRS]
    divisors={d for value in diffs if 1<(d:=gcd(value,n))<n}
    g=gcd(prod(diffs)%n,n)
    # A proper product gcd can join hits from distinct terms.
    if 1<g<n:assert divisors
    return diffs,divisors,g

def divisor_weights(powers):
    items=[(1,1)]
    for p,e in powers:
        old=items.copy()
        for k in range(1,e+1):
            items.extend((d*p**k,v*(p-1)*p**(k-1)) for d,v in old)
    return items

def terms_mask(s,order):
    mask=0
    for slot,(i,j) in enumerate(PAIRS):
        if (i*s-j)%order==0 or (i*s+j)%order==0:mask|=(1<<slot)
    return mask

def law(oracle,p,sign,s):
    g=p-sign
    h=g//gcd(g,M)
    factors=oracle.factors(h) if h>1 else []
    assert prod(q**e for q,e in factors)==h
    weights=divisor_weights(factors)
    assert sum(w for d,w in weights)==h
    # gcd classes group together comparisons that admit the same divisors of h.
    hits=defaultdict(int)
    for slot,(i,j) in enumerate(PAIRS):
        for e in {i*s-j,i*s+j}:
            hits[gcd(e,h)] |= 1<<slot
    signatures=Counter()
    for order,weight in weights:
        mask=0
        for d,covered in hits.items():
            if d%order==0:mask|=covered
        signatures[mask]+=weight
    assert sum(signatures.values())==h
    return h,tuple(factors),signatures

def local_order(seed,p,group):
    h,factors,_=group
    if seed=="base2":
        z=pow(2,M,p)
        def unit(k):return pow(z,k,p)==1
    else:
        t=trace(M,3,p)
        def unit(k):return trace(k,t,p)==2
    assert unit(h)
    t=h
    for q,e in factors:
        for _ in range(e):
            if not unit(t//q):break
            t//=q
    return t

def random_split(laws):
    # Squarefree n. No proper divisor in any term iff all local masks are identical.
    common=set.intersection(*(set(row[2]) for row in laws))
    denominator=prod(row[0] for row in laws)
    return 1-Fraction(sum(prod(row[2][key] for row in laws) for key in common),denominator)

def population():
    cases={}
    def add(labels,leafs,walls):
        for r in labels:
            ident=r["id"]
            assert ident not in cases and ident in leafs and ident in walls
            f={int(p,16):int(e) for p,e in (pair.split("^") for pair in r["factors"].split(","))}
            n=int(r["n_hex"],16)
            assert prod(p**e for p,e in f.items())==n
            operand=int(leafs[ident],16) if leafs[ident] else 0
            factors={}
            rem=operand
            if operand:
                assert n%operand==0
                for p,e in f.items():
                    k=0
                    while rem%p==0:rem//=p;k+=1
                    if k:factors[p]=k
                assert rem==1
            assert not operand or len(factors)>1
            cases[ident]=dict(panel=ident[0],n=n,operand=operand,fac=factors,wall=walls[ident])
    op=records(SELECT/"router_op.tsv")
    leaves={r["id"]:r["operand_hex"] for r in op if r["router_threshold"]=="513"}
    costs=defaultdict(list)
    for k in range(4):
        for r in records(STAGES/f"confirmation_{k}.tsv.gz"):
            if r["arm"]=="crossover":
                assert r["status"]=="ok"
                costs[r["id"]].append(int(r["external_ns"]))
    assert all(len(v)==4 for v in costs.values())
    add(records(STAGES/"confirmation_inputs.tsv.gz"),leaves,{i:median(v) for i,v in costs.items()})
    e=records(SELECT/"challenge_routes.tsv")
    assert all(int(r["leaf_entries"])<=1 for r in e)
    leaves={r["id"]:r["operand_hex"] for r in e}
    med=records(SELECT/"challenge_medians.tsv")
    costs={r["id"]:float(r["capped_ms"])*10**6 for r in med if r["arm"]=="router_513" and r["ok"]=="4"}
    add(records(SELECT/"challenge_inputs.tsv.gz"),leaves,costs)
    return cases

def selfcheck():
    # Check cyclic pigeonhole and signatures by enumerating all group generators.
    pairs=[(i,j) for i in range(1,6) for j in range(6)]
    for h in range(1,36):
        for s in range(h):
            assert any((i*s-j)%h==0 or (i*s+j)%h==0 for i,j in pairs)
    for n in (7*11,13*17,19*23):
        for arm,seed in product(ARMS,SEEDS):
            result=direct(n,arm,seed)
            assert all(n%d==0 for d in result[1])
    for h in range(1,45):
        for s in (7,11,63,97):
            enumerated=Counter(terms_mask(s,h//gcd(h,j)) for j in range(h))
            counted=Counter()
            for d in range(1,h+1):
                if h%d==0:
                    counted[terms_mask(s,d)]+=sum(gcd(i,d)==1 for i in range(1,d+1))
            assert enumerated==counted

def main():
    selfcheck()
    cases=population()
    oracle=Pari(PARI_LIB)
    class Cached:
        @staticmethod
        @cache
        def factors(h):return tuple(oracle.factors(h))
    rows=[];traces=[]
    probabilities={};actual={}
    costs={i:c["wall"] for i,c in cases.items()}
    try:
        for ident,c in sorted(cases.items()):
            n=c["operand"]
            if not 128<=n.bit_length()<=256:continue
            ps=sorted(c["fac"])
            assert all(c["fac"][p]==1 for p in ps),"squarefree required for exact signature law"
            for arm in ARMS:
                s=stride(arm,n)
                laws={(p,sign):law(Cached,p,sign,s) for p,sign in product(ps,(1,-1))}
                best=max(random_split([laws[p,v] for p,v in zip(ps,signs)]) for signs in product((1,-1),repeat=len(ps)))
                probabilities[ident,arm]=best
                for seed in SEEDS:
                    diff,factors,g=direct(n,arm,seed)
                    sigs=[]
                    for p in ps:
                        symbol=pow(5,(p-1)//2,p)
                        assert symbol in (1,p-1)
                        sign=1 if seed=="base2" or symbol==1 else -1
                        model=laws[p,sign]
                        t=local_order(seed,p,model)
                        mask=terms_mask(s,t)
                        oracle_mask=sum((1<<slot) for slot,v in enumerate(diff) if v%p==0)
                        assert mask==oracle_mask and model[2][mask]>0
                        sigs.append(mask)
                    assert (len(set(sigs))>1)==bool(factors)
                    actual[ident,arm,seed]=bool(factors)
                    traces.append(dict(id=ident,arm=arm,seed=seed,n_hex=f"{n:x}",bits=n.bit_length(),
                                       batch_gcd_hex=f"{g:x}",individual_gcds=",".join(f"{d:x}" for d in sorted(factors)) or "-"))
                rows.append(dict(id=ident,arm=arm,prime_factors=len(ps),bits=n.bit_length(),upper_probability=str(best),
                                 probability=float(best)))
    finally:oracle.lib.pari_close()
    assert len(cases)==168
    write("math_probabilities.tsv",rows);write("math_gcds.tsv",traces)
    out=[]
    for panels in ("op","qr","st","opqrst"):
        ids=[i for i in cases if i[0] in panels]
        eligible=[i for i in ids if (i,"operand") in probabilities]
        total=sum(costs[i] for i in ids)
        for arm in ARMS:
            r=dict(panels=panels,inputs=len(ids),reached=sum(bool(cases[i]["operand"]) for i in ids),eligible=len(eligible),
                   arm=arm,original_ms=total/10**6)
            for seed in SEEDS:
                hit=[i for i in eligible if actual[i,arm,seed]]
                credit=sum(costs[i] for i in hit)
                r.update({f"{seed}_splits":len(hit),f"{seed}_free_ratio":total/(total-credit)})
            for tries in (1,4):
                probs={i:float(1-(1-probabilities[i,arm])**tries) for i in eligible}
                credit=sum(costs[i]*probs[i] for i in eligible)
                r.update({f"random_{tries}_expected_splits":sum(probs.values()),f"random_{tries}_free_ratio":total/(total-credit)})
            out.append(r)
    write("math_summary.tsv",out)
    print("Eligible",sum(128<=c["operand"].bit_length()<=256 for c in cases.values()),"on",len(cases),"complete requests")
    for r in out:
        print(r["panels"],r["arm"],r["base2_splits"],r["trace3_splits"],round(r["random_4_free_ratio"],5))

if __name__=="__main__":main()
