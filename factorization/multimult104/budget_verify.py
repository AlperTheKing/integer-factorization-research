"""Verify four-prefix minima by ordinary elimination on monotone boxes, and by raw square products."""
import argparse
from bisect import bisect_right
import csv
from itertools import chain, zip_longest
from math import gcd, isqrt
from pathlib import Path
import sys
from budget import archive
from frontier import direct_productive, encode, positions, read_trace, rows_of


def insert(basis, v):
    while v:
        bit=v.bit_length()-1
        old=basis.get(bit)
        if old is None:
            basis[bit]=v
            return
        v^=old


def exclude(families, limit):
    cost=list(map(positions,families))
    tops=tuple(bisect_right(v,limit)-1 for v in cost)
    prefixes=[]
    for f,cap in zip(families,tops):
        saved=[{}]
        for poly in f[:cap]:
            basis=saved[-1].copy()
            for row in poly.rows:
                insert(basis,row.vector)
            saved.append(basis)
        prefixes.append(saved)
    def productive(upper):
        bases=sorted((f[q] for f,q in zip(prefixes,upper)),key=len,reverse=True)
        if any(0 in b for b in bases): return True
        merged=bases[0].copy()
        for base in bases[1:]:
            for v in base.values():
                insert(merged,v)
                if 0 in merged: return True
        return False
    stack=[((0,0,0,0),tops)]
    boxes=0
    while stack:
        lo,hi=stack.pop()
        spare=limit-sum(v[k] for v,k in zip(cost,lo))
        if spare<0: continue
        # A coordinate cannot exceed its available budget with all others at their lower endpoint.
        hi=tuple(min(y,bisect_right(v,v[x]+spare)-1) for x,y,v in zip(lo,hi,cost))
        boxes+=1
        if not productive(hi): continue
        if sum(v[k] for v,k in zip(cost,hi))<=limit:
            raise ValueError(f"found productive cheaper allocation {hi}")
        dim=max(range(4),key=lambda i:cost[i][hi[i]]-cost[i][lo[i]])
        mid=(lo[dim]+hi[dim])//2
        if mid>=hi[dim]: raise ValueError("degenerate box")
        stack.append((lo,hi[:dim]+(mid,)+hi[dim+1:]))
        stack.append((lo[:dim]+(mid+1,)+lo[dim+1:],hi))
    return boxes


def check_witness(raw, n, lengths, ids, p, q):
    x=rhs=1
    if len(set(ids))!=len(ids): raise ValueError("repeated support row")
    for label in ids:
        rank,poly,index=map(int,label.split(":"))
        if not 1<=rank<=4 or not 1<=poly<=lengths[rank-1]:
            raise ValueError("row outside claimed prefix")
        _,disp,a,b,k,_,rows=raw[rank-1][poly-1]
        if not any(i==index for i,_ in rows): raise ValueError("not a retained native row")
        y=abs(a*(index-disp)+b)
        x=x*y%n
        rhs*=y*y-k*n
    z=isqrt(rhs)
    if z*z!=rhs or (x*x-z*z)%n or gcd(x-z,n) not in (p,q):
        raise ValueError("invalid integer square witness")


def check_tenth(families, limit):
    """Test every coordinatewise maximal 10%-affordable prefix using ordinary rank."""
    costs=list(map(positions,families))
    count=0
    for i,ci in enumerate(costs[0]):
        if ci>limit: break
        for j,cj in enumerate(costs[1]):
            if ci+cj>limit: break
            for k,ck in enumerate(costs[2]):
                spare=limit-ci-cj-ck
                if spare<0: break
                l=bisect_right(costs[3],spare)-1
                left=spare-costs[3][l]
                take=(i,j,k,l)
                if any(m+1<len(c) and c[m+1]-c[m]<=left for m,c in zip(take,costs)):
                    continue
                if direct_productive(chain.from_iterable(rows_of(f,q) for f,q in zip(families,take))):
                    raise ValueError(f"10% budget witness at {take}")
                count+=1
    if not count: raise ValueError("empty maximal-prefix check")
    return count


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ("minima","archive"): ap.add_argument(arg,type=Path)
    ap.add_argument("streams",nargs=4,type=Path)
    args=ap.parse_args()
    old=archive(args.archive)
    with args.minima.open() as f:
        records={r["n_hex"]:r for r in csv.DictReader(f,delimiter="\t")}
    w=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    w.writerow("seed id bits n_hex certified_minimum cheaper_boxes square_support maximal_10pct_allocations".split())
    for group in zip_longest(*(read_trace(path) for path in args.streams)):
        if None in group or len({g[0] for g in group})!=1:
            raise ValueError("unaligned grid")
        key=group[0][0]
        hx=key[3]
        raw=[g[1] for g in group]
        raw[0]=old[hx]
        r=records.pop(hx)
        n=int(hx,16)
        p,q=map(int,(r["factor"],r["cofactor"]))
        families=encode(n,p,q,raw)
        lengths=tuple(map(int,r["prefix_lengths"].split(",")))
        best=int(r["minimum_positions"])
        if sum(positions(f)[k] for f,k in zip(families,lengths))!=best:
            raise ValueError("wrong witness cost")
        ids=r["witness"].split(",")
        check_witness(raw,n,lengths,ids,p,q)
        count=exclude(families,best-1)
        maximal=check_tenth(families,int(r["rank1_positions"])//10)
        w.writerow([*key,best,count,len(ids),maximal])
        sys.stdout.flush()
    if records: raise ValueError("missing verified inputs")
