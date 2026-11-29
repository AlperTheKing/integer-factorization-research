"""Reconcile native trials with proven element orders and bound finite search coverage."""
import argparse
import csv
from collections import Counter, defaultdict
from functools import cache
from math import gcd, lcm
from statistics import mean, median

from order_audit import MULTIPLIERS, read


@cache
def exponent(bound):
    m=lcm(*range(1,bound+1))
    return m//(m&-m)


def success(row,j,bound,b2=1,depth=64):
    order=int(row[f"order{j}"])
    odd=order//(order&-order)
    v=(order&-order).bit_length()-1
    return (bool(int(row[f"top_divisor_hex{j}"],16)) and v<=depth+1 and
            odd//gcd(odd,exponent(bound)) <= b2)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("orders","manifest","primary","replication","probes"):
        p.add_argument(arg)
    args=p.parse_args()
    labels={int(r["n_hex"],16):r for r in read(args.manifest)}
    if len(labels)!=192:
        raise ValueError("unexpected balanced cohort")
    by=defaultdict(dict)
    for r in read(args.orders):
        n,k=int(r["n_hex"],16),int(r["k"])
        if n not in labels or k not in MULTIPLIERS or k in by[n]:
            raise ValueError("bad order key")
        if any(r[s]!=labels[n][s] for s in ("seed","bits","id")):
            raise ValueError("order/manifest mismatch")
        by[n][k]=r
    if set(by)!=set(labels) or any(len(x)!=4 for x in by.values()):
        raise ValueError("missing orders")
    times={}
    for i,path in enumerate((args.primary,args.replication),1):
        for r in read(path):
            if r["panel"]=="two-prime" and r["method"]=="direct-moment0":
                n=int(r["n_hex"],16)
                if n not in by or n in times:
                    raise ValueError("bad timing key")
                times[n]=(i,median(map(int,r["wall_ns"].split(",")))/1000)
    if set(times)!=set(by):
        raise ValueError("missing timing records")
    checked=set()
    for r in read(args.probes):
        n=int(r["n_hex"],16)
        if n not in by:
            continue
        case=by[n]
        b=int(r["branch"])
        if b in (0,1,8):
            predicted=success(case[1],0,32)
        elif b==2:
            predicted=success(case[1],0,32,depth=6)
        elif b==3:
            predicted=success(case[1],0,128)
        elif b==4:
            predicted=success(case[1],0,32,1024)
        elif b==5:
            predicted=any(success(case[1],j,32) for j in (0,1))
        elif b==6:
            predicted=any(success(row,0,32) for row in case.values())
        elif b==7 or 200<=b<204:
            row=case[1 if b==7 else MULTIPLIERS[b-200]]
            predicted=bool(int(row["mixed_divisor_hex"],16))
        elif 100<=b<108:
            idx=b-100
            predicted=success(case[MULTIPLIERS[idx//2]],idx%2,32)
        else:
            raise ValueError("unknown probe branch")
        d=int(r["divisor_hex"],16)
        if (n,b) in checked or int(r["residual_hex"],16)!=n or bool(d)!=predicted or (d and (not 1<d<n or n%d)):
            raise ValueError(f"native/independent disagreement for {n:x}, branch {b}")
        checked.add((n,b))
    if len(checked)!=192*21:
        raise ValueError("missing native probes")
    print(f"# Exact orders of {192*16} generators; {len(checked)} per-input native results reconciled. "
          "The model grants free complete solutions on hits, measured direct classical MPQS on misses.")
    print("scope","policy","inputs","possible_splits","direct_us","free_hit_model_us","direct/model",sep="\t")
    def emit(label,ids,rule,scope):
        hits={n for n in ids if rule(by[n])}
        total=sum(times[n][1] for n in ids)
        left=sum(times[n][1] for n in ids if n not in hits)
        print(scope,label,len(ids),len(hits),f"{total/len(ids):.3f}",f"{left/len(ids):.3f}",
              f"{total/left:.3f}" if left else "unbounded",sep="\t")
    for scope,ids in [("primary",[n for n in by if times[n][0]==1]),
                      ("replication",[n for n in by if times[n][0]==2]),("all",list(by))]:
        for bound,b2 in ((32,1),(32,1024),(128,65536),(512,1),(512,65536),(2048,1),(2048,4194304)):
            def rule(c,k,j):
                return success(c[k],j,bound,b2)
            emit(f"B{bound}/R{b2}-first",ids,lambda c:rule(c,1,0),scope)
            emit(f"B{bound}/R{b2}-four-k-first",ids,lambda c:any(rule(c,k,0) for k in c),scope)
            emit(f"B{bound}/R{b2}-all16",ids,lambda c:any(rule(c,k,j) for k in c for j in range(4)),scope)
        emit("mixed-B32-all-k",ids,lambda c:any(int(x["mixed_divisor_hex"],16) for x in c.values()),scope)
        emit("order-known-individual-first",ids,lambda c:int(c[1]["top_divisor_hex0"],16),scope)
        emit("order-known-individual-all16",ids,
             lambda c:any(int(x[f"top_divisor_hex{j}"],16) for x in c.values() for j in range(4)),scope)
        emit("entire-generated-2-torsion-k1",ids,lambda c:int(c[1]["productive_forms"]),scope)
        emit("entire-generated-2-torsion-all-k",ids,lambda c:any(int(x["productive_forms"]) for x in c.values()),scope)
    rows=[r for case in by.values() for r in case.values()]
    print("# Generated 2-torsion size (across discriminants):",sorted(Counter(int(r["two_torsion_size"]) for r in rows).items()))
    print("# Discriminants with productive 2-torsion:",sum(bool(int(r["productive_forms"])) for r in rows))
    print("# Productive subgroup but no productive top of an individual generator:",
          sum(bool(int(r["productive_forms"])) and not any(int(r[f"top_divisor_hex{j}"],16) for j in range(4))
              for r in rows))
    print("# Largest valuation at 2 of an individual certified order:",
          max((o&-o).bit_length()-1 for r in rows for o in [int(r[f"order{j}"]) for j in range(4)]))


if __name__=="__main__":
    main()
