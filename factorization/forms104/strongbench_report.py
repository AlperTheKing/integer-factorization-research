"""Verify all strong per-k results against exact element orders and summarize complete timings."""
import argparse
import csv
from math import gcd, lcm
from pathlib import Path
from statistics import mean, median


def read(path):
    with path.open() as f:
        return list(csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t"))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ("manifest","orders","timings"):
        ap.add_argument(arg,type=Path)
    args=ap.parse_args()
    ids={int(r["n_hex"],16):r for r in read(args.manifest)}
    if len(ids)!=192 or any(int(r["p_hex"],16)*int(r["q_hex"],16)!=n for n,r in ids.items()):
        raise ValueError("invalid manifest")
    orders={}
    for r in read(args.orders):
        n,k=int(r["n_hex"],16),int(r["k"])
        if n not in ids or k not in (1,3,5,7) or (n,k) in orders:
            raise ValueError("duplicate or unknown order record")
        orders[n,k]=int(r["order0"]),int(r["top_divisor_hex0"],16)
    if len(orders)!=4*len(ids):
        raise ValueError("missing order certificates")
    exponents={b:lcm(*range(1,b+1)) for b in (128,512)}
    timings={}
    names=["direct-classical-MPQS","noop-classical-MPQS"]
    bounds=[(128,65536),(512,0),(512,65536)]
    for b,s in bounds:
        names.extend(f"B{b}-S{s}-k{k}" for k in (1,3,5,7))
    names.append("B512-S65536-four-k")
    for r in read(args.timings):
        n,m=int(r["n_hex"],16),int(r["method"])
        if n not in ids or not 0<=m<len(names) or (n,m) in timings:
            raise ValueError("unknown or duplicate method")
        if any(r[f]!=ids[n][f] for f in ("seed","id","bits")):
            raise ValueError("incorrect input labels")
        b,s,k=map(int,(r["B1"],r["B2"],r["k"]))
        chosen,div=int(r["split_k"]),int(r["divisor_hex"],16)
        if m<2:
            expected=(0,0,0)
            ks=()
        elif m==14:
            expected=(512,65536,0)
            ks=(1,3,5,7)
        else:
            expected=(*bounds[(m-2)//4],1+2*((m-2)%4))
            ks=(k,)
        if (b,s,k)!=expected:
            raise ValueError("incorrect policy parameters")
        prediction=(0,0)
        for j in ks:
            order,top=orders[n,j]
            odd=order//(order & -order)
            residual=odd//gcd(odd,exponents[b])
            if residual<=max(1,s) and top:
                prediction=j,top
                break
        if (chosen,div)!=prediction or div and (div<=1 or div>=n or n%div):
            raise ValueError(f"certified order and observed split disagree for n={n:x}, method={m}")
        means=[]
        for c in ("wall_ns","cpu_ns"):
            samples=list(map(int,r[c].split(",")))
            if len(samples)!=6 or min(samples)<=0:
                raise ValueError("incomplete timing samples")
            means.append(median(samples)/1000)
        timings[n,m]=(*means,bool(div))
    if len(timings)!=192*len(names):
        raise ValueError("incomplete timing records")
    print("# Verified 192 complete outputs for 15 policies, six timed repetitions and one warmup each.")
    print("# All 2304 individual branch results and 192 four-multiplier first hits match the archived exact element orders and ambiguity divisors.")
    print("cohort\tinputs\tmethod\thits\twall_us\tcpu_us\tnoop_wall/method_wall")
    for cohort in ("primary","replication","all"):
        ns=[n for n,r in ids.items() if cohort=="all" or ((cohort=="primary")==(int(r["seed"])<=104711))]
        if len(ns)!=(192 if cohort=="all" else 96):
            raise ValueError("incorrect cohort size")
        noop=mean(timings[n,1][0] for n in ns)
        for m,name in enumerate(names):
            wall,cpu=(mean(timings[n,m][j] for n in ns) for j in (0,1))
            print(cohort,len(ns),name,sum(timings[n,m][2] for n in ns),f"{wall:.3f}",f"{cpu:.3f}",f"{noop/wall:.4f}",sep="\t")
        for label,ms in (("free-any-k-B128-S65536",range(2,6)),("free-any-k-B512-S0",range(6,10)),
                         ("free-any-k-B512-S65536",range(10,14)),("free-union",range(2,14))):
            miss=[n for n in ns if not any(timings[n,m][2] for m in ms)]
            wall,cpu=(sum(timings[n,1][j] for n in miss)/len(ns) for j in (0,1))
            print(cohort,len(ns),label,len(ns)-len(miss),f"{wall:.3f}",f"{cpu:.3f}",f"{noop/wall:.4f}",sep="\t")


if __name__=="__main__":
    main()
