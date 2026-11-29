"""Finite-order predictions, first-stage checks and optimistic full-service ceilings."""
from functools import lru_cache
from math import gcd, isqrt, lcm
from statistics import median
import sys

from shift_orders import inputs, orders, read


@lru_cache(None)
def exponent(b):
    return lcm(*range(1,b+1))


def floor_sum(n,m,a,b):
    """Sum floor((a*i+b)/m), i=0 through n-1, via Euclidean reciprocity."""
    s=0
    while True:
        if a>=m:
            s+=(n-1)*n*(a//m)//2
            a%=m
        if b>=m:
            s+=n*(b//m)
            b%=m
        y=a*n+b
        if y<m:
            return s
        n,b=divmod(y,m)
        m,a=a,m


def accessible(d,t,h,j):
    if d<(h+1)*(j+1):
        return True
    a=t%d
    def low(k):
        return (h + floor_sum(h,d,k,k) - floor_sum(h,d,k,k+d-j-1))>0
    return low(a) or low((-a)%d)


def local_events(d,t,span,grid,tree=False):
    # A bit per sign retains differences between collisions at the same slot.
    events={}
    if grid:
        for h in range(1,span+1):
            a=(h*t)%d
            for off,sign in ((a,2),((-a)%d,1)):
                for j in range(off,span+1,d):
                    events[h,j]=events.get((h,j),0)|sign
    else:
        step=30*(span//4) if tree else 30
        centers=span if tree else (span*span+3)//4
        for e in range(d,step*centers+step//2+1,d):
            h=(e+step//2)//step
            j=e-step*h
            if 1<=h<=centers and gcd(j,30)==1:
                key=h,abs(j)
                events[key]=events.get(key,0)|(1 if j>0 else 2)
    return events


def stageone(da,db,b):
    def ends(e):
        a,c=da//gcd(da,e),db//gcd(db,e)
        return (a==1)!=(c==1) or (a==2)!=(c==2), (a==c and a<=2)
    resolved,saturated=ends(exponent(b))
    if resolved or not saturated:
        return resolved,saturated
    e=1
    for l in range(2,b+1):
        if any(l%k==0 for k in range(2,isqrt(l)+1)):
            continue
        v=l
        while v<=b:
            e*=l
            if ends(e)[0]:
                return True,True
            v*=l
    return False,True


def predict(p,q,da,db,b,span,policy,tree=False):
    ok,saturated=stageone(da,db,b)
    if ok or saturated:
        return int(ok)
    n=p*q
    start=isqrt(4*n-1)+1
    t=n+1-start
    e=exponent(b)
    for grid in (False,True):
        if not policy & (2 if grid else 1):
            continue
        a=local_events(da//gcd(da,e),t,span,grid,tree)
        c=local_events(db//gcd(db,e),t,span,grid,tree)
        if a!=c or (grid and any(j==h*(p+q-start) for h,j in a)):
            return 3 if grid else 2
    return 0


def validate():
    # Exhaustive small moduli also exercise nonunit centers t and boundary ties.
    for d in range(1,80):
        for t in range(d):
            for h in (1,2,5,11,23):
                for j in (0,1,3,8):
                    want=any(min(k*t%d,(-k*t)%d)<=j for k in range(1,h+1))
                    assert want==accessible(d,t,h,j)
    od=orders()
    ns={n:(p,q) for _,_,p,q,n in inputs()}
    checked=0
    for r in read("collision104-shift.tsv"):
        fields=r["method"].split("-")
        if len(fields)<3:
            continue
        group,kind,b,*s=fields
        span=int(s[0]) if s else 1
        p,q=ns[int(r["n_hex"],16)]
        policy=("one","wheel","grid","both").index(kind)
        stage=predict(p,q,od[p,group],od[q,group],int(b),span,policy)
        g=int(r["divisor_hex"],16)
        assert stage==int(r["hit_a"]) and ((g in (p,q)) if stage else g==0),r
        checked+=1
    assert checked==5280
    print(f"complete_stage_predictions={checked} small_interval_checks=63200")


def weighted_inputs():
    od=orders()
    ordinary=[(p,q,n) for _,panel,p,q,n in inputs() if panel=="ordinary"]
    w={}
    for file,method in (("lp104-multiplier.tsv","1"),("hyper104-bench.tsv","0"),
                        ("collision104-shift.tsv","classical")):
        for row in read(file):
            if row["method"]==method:
                w[int(row["n_hex"],16)]=median(map(int,row["wall_ns"].split(",")))
    assert len(ordinary)==462
    return ordinary,w


def ceilings():
    od=orders()
    ordinary,w=weighted_inputs()
    total=sum(w[n] for p,q,n in ordinary)
    print("bound","dimension","group","inputs","possible","free_max_speedup",sep="\t")
    for b in (1,16,64,256,1024):
        e=exponent(b)
        for h in (8,32,64,128,1024,4096,16384,65536,262144,1048576):
            cand={k:set() for k in ("minus","lucas")}
            for p,q,n in ordinary:
                t=n+1-isqrt(4*n-1)-1
                for group in cand:
                    if any(accessible(od[x,group]//gcd(od[x,group],e),t,h,h) for x in (p,q)):
                        cand[group].add(n)
            cand["either"]=cand["minus"]|cand["lucas"]
            for group,ns in cand.items():
                missed=total-sum(w[n] for n in ns)
                print(b,h,group,len(ordinary),len(ns),f"{total/missed:.6f}" if missed else "inf",sep="\t")


def minima():
    od=orders()
    ordinary,w=weighted_inputs()
    full=sum(w[n] for _,_,n in ordinary)
    print("bound","group","goal","minimum_dimension","reachable","free_before","free_at",sep="\t")
    for b in (64,256,1024):
        e=exponent(b)
        pivots={k:[] for k in ("minus","lucas","either")}
        for p,q,n in ordinary:
            t=n-isqrt(4*n-1)
            first={}
            for group in ("minus","lucas"):
                ds=[od[v,group]//gcd(od[v,group],e) for v in (p,q)]
                lo,hi=0,isqrt(min(ds))+1
                while hi-lo>1:
                    mid=(lo+hi)//2
                    if any(accessible(d,t,mid,mid) for d in ds): hi=mid
                    else: lo=mid
                first[group]=hi
                pivots[group].append((hi,w[n]))
            pivots["either"].append((min(first.values()),w[n]))
        for group,events in pivots.items():
            from itertools import groupby
            rest=full
            hits=0
            for h,g in groupby(sorted(events),key=lambda x:x[0]):
                block=list(g)
                old=rest
                hits+=len(block)
                rest-=sum(t for _,t in block)
                for goal in (2,10,20):
                    if goal*old>full>=goal*rest:
                        s=full/rest if rest else float("inf")
                        print(b,group,goal,h,hits,f"{full/old:.6f}",f"{s:.6f}",sep="\t")


def validate_tree():
    od=orders()
    ns={n:(p,q) for _,_,p,q,n in inputs(holdout=True)}
    checked=0
    for r in read("collision104-shift-fast.tsv"):
        f=r["method"].split("-")
        if len(f)==1:
            continue
        group=f[0]
        if f[1]=="one":
            b,span,mode=int(f[2]),1,0
        else:
            b,span,mode=int(f[3]),int(f[4]),{"wheel":1,"grid":2}[f[2]]
        p,q=ns[int(r["n_hex"],16)]
        stage=predict(p,q,od[p,group],od[q,group],b,span,mode,True)
        d=int(r["divisor_hex"],16)
        assert stage==int(r["hit_a"]) and ((d in (p,q)) if stage else d==0),r
        checked+=1
    assert checked==924
    print(f"matched_tree_stage_decisions={checked}")


if __name__=="__main__":
    if sys.argv[1:]==["check"]:
        validate()
    elif sys.argv[1:]==["ceilings"]:
        ceilings()
    elif sys.argv[1:]==["tree"]:
        validate_tree()
    elif sys.argv[1:]==["minima"]:
        minima()
    else:
        raise SystemExit("use check or ceilings")
