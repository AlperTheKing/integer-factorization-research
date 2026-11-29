"""Local-modulus collision coverage from independently certified prime orders."""
import argparse
import ast
import csv
import re
import subprocess
from collections import defaultdict
from functools import lru_cache
from math import gcd, isqrt, lcm, prod
from pathlib import Path
from statistics import median

RESULTS=Path(__file__).resolve().parents[1]/"results"
MANIFESTS=("lp104-inputs.tsv","hyper104-inputs.tsv","collision104-inputs.tsv")


def records(path):
    with open(path) as f:
        yield from csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t")


def inputs():
    ns={}
    for name in MANIFESTS:
        for row in records(RESULTS/name):
            panel=row.get("panel","ordinary")
            if name[:5]=="hyper" and panel!="ordinary":
                continue
            n,p,q=(int(row[k],16) for k in ("n_hex","p_hex","q_hex"))
            assert p*q==n and p<q and n not in ns
            ns[n]=(p,q,name.split("-")[0],panel)
    return ns


def make_certificate(primes,gp):
    pending=set(primes)
    factors={2:{}}
    while pending:
        batch=sorted(pending-factors.keys())
        query="".join("{my(z=factor("+str(p-1)+"));print(z[,1]~,z[,2]~)}\n" for p in batch)
        proc=subprocess.run([gp,"-qf"],input=query,capture_output=True,text=True,check=True)
        lines=proc.stdout.splitlines()
        assert not proc.stderr and len(lines)==len(batch)
        pending=set()
        for p,line in zip(batch,lines):
            match=re.fullmatch(r"(\[.*?\])(\[.*?\])",line)
            ps,ex=(ast.literal_eval(s) for s in match.groups())
            f=dict(zip(ps,ex,strict=True))
            assert prod(t**e for t,e in f.items())==p-1
            factors[p]=f
            pending.update(f)
    print("prime","primitive_root","order2","p_minus_one",sep="\t")
    for p,f in sorted(factors.items()):
        g=1 if p==2 else next(g for g in range(2,p) if
               pow(g,p-1,p)==1 and all(pow(g,(p-1)//t,p)!=1 for t in f))
        d=1 if p==2 else p-1
        for t in f:
            while d%t==0 and pow(2,d//t,p)==1:
                d//=t
        print(p,g,d,",".join(f"{t}^{e}" for t,e in sorted(f.items())),sep="\t")


def check_certificate(path):
    certified={}
    for row in records(path):
        p,g,d=(int(row[k]) for k in ("prime","primitive_root","order2"))
        assert p not in certified
        f=dict(tuple(map(int,s.split("^"))) for s in row["p_minus_one"].split(",") if s)
        if p==2:
            assert not f and g==d==1
        else:
            assert all(t in certified and e>=1 for t,e in f.items())
            assert prod(t**e for t,e in f.items())==p-1
            assert pow(g,p-1,p)==1 and all(pow(g,(p-1)//t,p)!=1 for t in f)
            assert d>0 and (p-1)%d==0 and pow(2,d,p)==1
            assert all(pow(2,d//t,p)!=1 for t in f if d%t==0)
        certified[p]=d
    return certified


@lru_cache(None)
def pairs(side):
    return sorted(((a,b) for a in range(1,side+1) for b in range(1,side+1) if gcd(a,b)==1),
                  key=lambda pair:(pair[0]*pair[1],*pair))


@lru_cache(None)
def divisors(k):
    return [(r,k//r) for r in range(1,k+1) if k%r==0]


def offsets(p,q,a,b,u,v,M=None):
    """Exact earliest accepted j, proper-gcd j, and geometric p/q sum opportunity."""
    k=a*b
    if M is None:
        M=1+isqrt(4*k*p*q-1)
    ep,eq=a*q+b*p-M,a*p+b*q-M
    x,y=ep%u,eq%v
    inf=1<<200
    proper=min(x,y) if x!=y else (x+min(u,v) if u!=v else inf)
    # A single full collision is visited before the first proper gcd only if x=y.
    # A verified square then requires two factors separating p and q.
    earliest=proper
    if x==y:
        for r,s in divisors(k):
            j=r*p+s*q-M
            if j<earliest and j%u==x and j%v==y:
                earliest=j
    return earliest,proper,min(r*p+s*q-M for r,s in divisors(k))


def brute():
    checked=0
    for p,q in [(11,13),(11,31),(17,41),(31,43),(53,97),(73,89)]:
        for E in (1,2,6,30):
            d=[next(j for j in range(1,t) if pow(2,E*j,t)==1) for t in (p,q)]
            n=p*q
            for a,b in pairs(7):
                m=1+isqrt(4*a*b*n-1)
                y=pow(2,E*(a*n+b-m),n)
                first,proper,geom=offsets(p,q,a,b,*d,m)
                for j in range(min(first,120)+1):
                    g=gcd(y-pow(2,E*j,n),n)
                    z=m+j
                    s=isqrt(z*z-4*a*b*n)
                    good=g not in (1,n) or (g==n and s*s==z*z-4*a*b*n and
                            1<gcd((z-s)//2,n)<n)
                    assert good==(j==first)
                    checked+=1
    return checked


def audit_calls(path,ns,orders):
    decisions=0
    localized=0
    for row in records(path):
        name=row["method"]
        match=re.fullmatch(r"(product|individual|block|geometric)-(\d+)-(\d+)",name)
        if not match:
            continue
        n=int(row["n_hex"],16)
        p,q,*_=ns[n]
        pair_limit,h=map(int,match.groups()[1:])
        candidates=pairs(8)[:pair_limit]
        first=min(offsets(p,q,a,b,orders[p],orders[q])[0] for a,b in candidates)
        split=int(row["divisor_hex"],16)
        assert (split in (p,q)) if first<h else split==0
        j=int(row["offset"])
        if j!=2**32-1:
            a,b=int(row["hit_a"]),int(row["hit_b"])
            assert (a,b) in candidates and j<h
            m=1+isqrt(4*a*b*n-1)
            g=gcd(pow(2,a*n+b-m,n)-pow(2,j,n),n)
            assert g==split or (g==n and isqrt((m+j)**2-4*a*b*n)**2==(m+j)**2-4*a*b*n)
            localized+=1
        decisions+=1
    assert decisions==3300
    return decisions,localized


def weights(ns):
    values={}
    for name,method in (("lp104-multiplier.tsv","1"),("hyper104-bench.tsv","0"),
                        ("collision104-bench.tsv","classical")):
        path=RESULTS/name
        if not path.exists():
            continue
        for row in records(path):
            n=int(row["n_hex"],16)
            if n in ns and row["method"]==method:
                samples=list(map(int,row["wall_ns"].split(",")))
                assert len(samples)>=4 and n not in values
                values[n]=median(samples)
    return values


def profiles(inputs,orders):
    for n,(p,q,source,panel) in inputs.items():
        for smooth,side,prefix in [(1,8,1),(1,8,9),(1,8,len(pairs(8))),
                                   (1,32,len(pairs(32))),(16,8,9),(64,8,9),(256,8,9)]:
            E=lcm(*range(1,smooth+1))
            u=orders[p]//gcd(orders[p],E)
            v=orders[q]//gcd(orders[q],E)
            choices=pairs(side)[:prefix]
            actual=[]
            full=[]
            for a,b in choices:
                m=1+isqrt(4*a*b*n-1)
                actual.append(offsets(p,q,a,b,u,v,m))
                full.append(offsets(p,q,a,b,(p-1)//gcd(p-1,E),(q-1)//gcd(q-1,E),m)[0])
            first,proper,geometry=map(min,zip(*actual))
            yield (source,panel,n,smooth,side,prefix,first,proper,geometry,min(full),int((u==1)!=(v==1)))


def summarize(data,times):
    groups=defaultdict(list)
    for row in data:
        source,panel,n,b,side,k,first,proper,geom,full,s1=row
        cohorts=[source+"-"+panel]
        if panel=="ordinary": cohorts+=["ordinary-pooled"]
        for cohort in cohorts:
            groups[cohort,b,side,k].append((n,first,proper,geom,full,s1))
    print("cohort","smooth_bound","side","pairs","terms","inputs","splits","proper_opportunities",
          "exact_square_opportunities","nongeometric_splits","full_order_model_splits",
          "stage1_single_factor","free_speedup","terms_for_free_10x","terms_for_free_20x",sep="\t")
    for key,rows in sorted(groups.items()):
        total=sum(times.get(r[0],0) for r in rows) if all(r[0] in times for r in rows) else 0
        thresholds={}
        if total:
            remaining=total
            for n,first,*_ in sorted(rows,key=lambda r:r[1]):
                remaining-=times[n]
                for goal in (10,20):
                    if remaining*goal<=total and goal not in thresholds:
                        thresholds[goal]=first+1
        for h in (128,2048,65536,1048576,16777216):
            miss=sum(times.get(n,0) for n,first,*_ in rows if first>=h)
            print(*key,h,len(rows),sum(r[1]<h for r in rows),sum(r[2]<h for r in rows),
                  sum(r[3]<h for r in rows),sum(r[1]<h<=r[3] for r in rows),
                  sum(r[4]<h for r in rows),sum(r[5] for r in rows),
                  ("%.5f"%(total/miss) if miss else "inf") if total else "NA",
                  thresholds.get(10,"NA"),thresholds.get(20,"NA"),sep="\t")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("operation",choices=["certify","inspect","summary","check","audit"])
    ap.add_argument("--gp",default="gp")
    ap.add_argument("--certificate",type=Path,default=RESULTS/"collision104-reach-orders.tsv")
    args=ap.parse_args()
    ns=inputs()
    primes={p for v in ns.values() for p in v[:2]}
    if args.operation=="certify":
        make_certificate(primes,args.gp)
        return
    orders=check_certificate(args.certificate)
    assert primes<=orders.keys()
    if args.operation=="check":
        print(f"certified_primes={len(orders)} labeled_primes={len(primes)} inputs={len(ns)} direct_gcd_cells={brute()}")
        return
    if args.operation=="audit":
        d,x=audit_calls(RESULTS/"collision104-bench.tsv",ns,orders)
        print(f"native_decisions={d} localized_witnesses={x}")
        return
    data=profiles(ns,orders)
    if args.operation=="inspect":
        print("source","panel","n_hex","smooth_bound","side","pairs","first","proper","square","full_order","stage1_single_factor",sep="\t")
        for source,panel,n,*row in data:
            print(source,panel,f"{n:x}",*row,sep="\t")
    else:
        summarize(data,weights(ns))


if __name__=="__main__":
    main()
