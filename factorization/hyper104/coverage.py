"""Exact reach of finite Fermat/Lawrence rectangles on certified two-prime products."""
import argparse
import csv
import heapq
from collections import Counter,defaultdict
from itertools import product
from math import gcd,isqrt,sqrt
from pathlib import Path


KMAX=65535
BUDGET=65536
PORTFOLIO=(1,2,3,5,6,7,10,12,14,15,20,21,24,28,30,35)
RECTANGLES=(1,4,16,64,256,1024,4096,16384,65535)


def ceilroot(x):
    return isqrt(x-1)+1


def near_events(p,q,K,L):
    """Return (multiplier, zero-based offset, coefficient of p, coefficient of q)."""
    n=p*q
    for v in range(1,isqrt(K)+1):
        for a,b,swap in ((p,q,False),(q,p,True)):
            y=v*b
            delta=isqrt(4*y*L-1)
            lo=v if y<L else max(v,(y+L-delta+a-1)//a)
            hi=min(K//v,(y+L+delta)//a)
            for u in range(lo,hi+1):
                if swap and u==v:
                    continue
                r,s=(v,u) if swap else (u,v)
                k=r*s
                at=r*p+s*q-ceilroot(4*k*n)
                assert 0<=at<L
                yield k,at,r,s


def minimum(p,q,K):
    """Exact minimum offset over all multipliers by monotonicity at fixed smaller coefficient."""
    best=None
    for s in range(1,isqrt(K)+1):
        # q>p makes r>=s on the smaller prime weakly better than the reversed orientation.
        limit=K//s
        below=min(limit,max(s,s*q//p))
        for r in {below,min(limit,below+1)}:
            k=r*s
            score=r*p+s*q-ceilroot(4*k*p*q)
            cand=(score,k,r,s)
            if best is None or cand<best:
                best=cand
    return best


def allocate(K,budget,max_ratio=4):
    """Allocate raw Fermat slots by diminishing modeled log-ratio coverage."""
    centers=Counter()
    for s in range(1,isqrt(K)+1):
        for r in range(s,min(max_ratio*s,K//s)+1):
            if gcd(r,s)==1:
                # An endpoint contributes one side of its log interval.
                centers[r*s]+=1 if r in (s,max_ratio*s) else 2
    # Strip the common factor 1/2 in the integer counts.
    weights={k:m/sqrt(sqrt(k)) for k,m in centers.items()}
    queue=[(-w,k) for k,w in weights.items()]
    heapq.heapify(queue)
    terms=Counter()
    for _ in range(budget):
        _,k=heapq.heappop(queue)
        terms[k]+=1
        t=terms[k]
        heapq.heappush(queue,(-weights[k]/(sqrt(t+1)+sqrt(t)),k))
    return dict(terms)


def squarefree_table(K):
    good=bytearray([1])*(K+1)
    for d in range(2,isqrt(K)+1):
        sq=d*d
        good[sq::sq]=bytes(K//sq)
    return good


def make_plans():
    plans={"fermat256":{1:256},"fermat65536":{1:BUDGET},
           "portfolio":dict.fromkeys(PORTFOLIO,4096)}
    for K in RECTANGLES:
        plans[f"rect{K}"]={k:BUDGET//K for k in range(1,K+1)}
    for K in (255,4095,65535):
        plans[f"log{K}"]=allocate(K,BUDGET)
    return plans


def pick(events,plan):
    # First matching k in the fixed plan insertion order (sorted below for log schedules).
    hits=[(k,*events[k]) for k in events.keys() & plan.keys() if events[k][0]<plan[k]]
    if not hits:
        return None
    return min(hits,key=lambda h:h[0])


def single(n,p,q,plans,squarefree):
    events={}
    for k,at,r,s in near_events(p,q,KMAX,BUDGET):
        record=(at,r,s)
        if k not in events or record<events[k]:
            events[k]=record
    hit=minimum(p,q,KMAX)
    assert hit[0]>=BUDGET and not events or hit[0]==min(t[0] for t in events.values())
    # Hart uses x=ceil(sqrt(480*i*N)), then tests x² mod N. As 2 sqrt(480*i*N)+1<N
    # on the benchmark, the residue equals x²-480*i*N, with a=2x in our coordinates.
    hart=[]
    for k,at,r,s in near_events(p,q,480*4096,2):
        if k%480==0 and r*p+s*q==2*ceilroot(k*n):
            hart.append((k,at,r,s))
    if hart:
        k,at,r,s=min(hart)
        x=ceilroot(k*n)
        val=x*x%n
        y=isqrt(val)
        assert y*y==val and 1<gcd(x-y,n)<n
    results={label:pick(events,plan) for label,plan in plans.items()}
    results["hart480"]=min(hart,default=None)
    def costopt(square_only):
        opts=[(k*(at+1),k,at,r,s) for k,(at,r,s) in events.items()
              if not square_only or squarefree[k]]
        best=min(opts,default=None)
        return best[1:] if best and best[0]<=BUDGET else None
    results["oracle-rectangle"]=costopt(False)
    results["oracle-squarefree-rectangle"]=costopt(True)
    # This grants a free choice of k and up to 65,536 positions after it, max 2^32 cells/input.
    results["oracle-multiplier"]=(hit[1],hit[0],*hit[2:]) if hit[0]<BUDGET else None
    return results,hit,events


def brute(p,q,K,L):
    got=set()
    for k in range(1,K+1):
        first=ceilroot(4*k*p*q)
        for at in range(L):
            a=first+at
            d=a*a-4*k*p*q
            b=isqrt(d)
            if b*b==d and 1<gcd(a-b,p*q)<p*q:
                got.add((k,at))
    return got


def check():
    cells=0
    for p,q in ((17,19),(17,31),(19,47),(29,43),(37,71),(53,101),(71,131)):
        for K,L in product((1,8,16),(1,2,9,31,100)):
            assert K<p
            events={(k,at) for k,at,r,s in near_events(p,q,K,L)}
            assert events==brute(p,q,K,L),(p,q,K,L,events^brute(p,q,K,L))
            first=min((rp*p+sq*q-ceilroot(4*rp*sq*p*q)) for rp in range(1,K+1)
                      for sq in range(1,K//rp+1))
            assert first==minimum(p,q,K)[0]
            cells+=1
    assert sum(allocate(255,65536).values())==65536
    print("Checked",cells,"exhaustive small rectangles and global minima.")


def records(path):
    with path.open() as f:
        yield from csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t")


def census(args):
    plans=make_plans()
    sf=squarefree_table(KMAX)
    if args.plans:
        with args.plans.open("w") as f:
            print("plan","k","terms",sep="\t",file=f)
            for name,plan in plans.items():
                if name.startswith("log"):
                    for k in sorted(plan):
                        print(name,k,plan[k],sep="\t",file=f)
    print("corpus","seed","id","bits","panel","n_hex","policy","found","k","offset","r","s",
          "global_min_offset","qualifying_k",sep="\t")
    for path in args.manifests:
        for row in records(path):
            n,p,q=[int(row[k],16) for k in ("n_hex","p_hex","q_hex")]
            assert n==p*q and min(p,q)>480*4096 and p<q and int(row["bits"])==n.bit_length()
            result,hit,events=single(n,p,q,plans,sf)
            for key,value in result.items():
                print(path.stem,row["seed"],row["id"],row["bits"],row.get("panel","ordinary"),
                      row["n_hex"],key,int(value is not None),*(value or (0,-1,0,0)),
                      hit[0],len(events),sep="\t")


def summary(path):
    data=defaultdict(list)
    for r in records(path):
        data[r["corpus"],r["panel"],r["policy"]].append(r)
    print("corpus","panel","policy","n","hits","hits_72_79","hits_80_87","hits_88_95","hits_96_104",sep="\t")
    for (corpus,panel,policy),rows in data.items():
        wins=[int(r["bits"]) for r in rows if int(r["found"])]
        print(corpus,panel,policy,len(rows),len(wins),
              *(sum(lo<=b<=hi for b in wins) for lo,hi in ((72,79),(80,87),(88,95),(96,104))),sep="\t")


def live(data,timings):
    oracle={(r["n_hex"],r["policy"]):r for r in records(data) if r["corpus"]=="hyper104-inputs"}
    cells=Counter()
    hits=Counter()
    seen=set()
    for row in records(timings):
        n=int(row["n_hex"],16)
        m=int(row["method"])
        if m<4:
            continue
        key=(m,n)
        assert key not in seen
        seen.add(key)
        policy=("fermat65536" if m==4 or 7<=m<=10 else "hart480" if m==5 else
                "fermat256" if m==6 else "portfolio")
        ref=oracle[row["n_hex"],policy]
        k,off,r,s=(int(ref[x]) for x in ("k","offset","r","s"))
        d=int(row["divisor_hex"],16)
        assert int(row["hit_k"])==k and bool(d)==bool(k)
        if k:
            at=r*d+s*(n//d)
            rev=s*d+r*(n//d)
            assert n%d==0 and 1<d<n and ceilroot(4*k*n)+off in (at,rev)
        observed_offset=(k//480-1 if m==5 else off) if k else (1<<32)-1
        assert int(row["offset"])==observed_offset
        cells[m]+=1
        hits[m]+=bool(k)
    assert len(seen)==396*11
    print("method","cases","verified_hits","verified_misses",sep="\t")
    for m in sorted(cells):
        print(m,cells[m],hits[m],cells[m]-hits[m],sep="\t")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="cmd",required=True)
    sub.add_parser("check")
    c=sub.add_parser("census")
    c.add_argument("manifests",nargs="+",type=Path)
    c.add_argument("--plans",type=Path)
    s=sub.add_parser("summary")
    s.add_argument("data",type=Path)
    lv=sub.add_parser("live")
    lv.add_argument("data",type=Path)
    lv.add_argument("timings",type=Path)
    a=ap.parse_args()
    if a.cmd=="check": check()
    elif a.cmd=="census": census(a)
    elif a.cmd=="summary": summary(a.data)
    else: live(a.data,a.timings)


if __name__=="__main__":
    main()
