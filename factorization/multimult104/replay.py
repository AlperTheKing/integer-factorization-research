"""Recover the first MPQS square using all visited ranks jointly or each rank separately."""
import argparse
import csv
import sys
from collections import Counter
from dataclasses import dataclass, field
from functools import cache
from itertools import zip_longest
from math import gcd, isqrt, prod
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"allrelations104"))
from prefix_verify import small_factors
from oracle_unrestricted import peel

RANKS=(1,2,3,4)
SHORT={"r2x4-r1":(4,(2,)), "r234x2-r1":(2,(2,3,4)), "r234x4-r1":(4,(2,3,4)),
       "r2x16-r1":(16,(2,)), "r234x16-r1":(16,(2,3,4))}


@cache
def split_native(r):
    if not 1<=r<1<<20:
        raise ValueError("native cofactor outside expected range")
    out=[]
    p=2
    while p*p<=r:
        if not r%p:
            e=0
            while not r%p:
                r//=p
                e+=1
            out.append((p,e))
        p=3 if p==2 else p+2
    if r>1:
        out.append((r,1))
    return tuple(out)


@dataclass
class Poly:
    rank:int
    ordinal:int
    length:int
    disp:int
    a:int
    b:int
    k:int
    base:tuple
    raw:list=field(default_factory=list)
    rows:list=field(default_factory=list)


def trace(path,rank,unrestricted):
    with path.open() as stream:
        for line in stream:
            t,*v=line.split()
            if t=="I":
                seed,ident,bits=map(int,v[:3])
                hx=v[3]
                pols=[]
            elif t=="P":
                length,disp,a,b,k,ev,pmax,*base=map(int,v)
                pol=Poly(rank,len(pols)+1,length,disp,a,b,k,tuple(sorted(base)))
                pols.append(pol)
            elif t=="K" and not unrestricted:
                i,r=map(int,v)
                pol.raw.append((i,r,split_native(r)))
            elif t=="U" and unrestricted:
                i,*items=map(int,v)
                if i!=len(pol.raw) or len(items)%2:
                    raise ValueError("nonconsecutive unrestricted index")
                factors=tuple(zip(items[::2],items[1::2]))
                pol.raw.append((i,prod(p**e for p,e in factors),factors))
            elif t=="Z":
                if unrestricted:
                    if len(pols)>4 or any(len(g.raw)!=g.length for g in pols):
                        raise ValueError("incomplete or excess all-position polynomial")
                else:
                    # The observer's native evaluator need not visit indices in numerical order.
                    for g in pols:
                        g.raw.sort(key=lambda entry:entry[0])
                        if len({r[0] for r in g.raw})!=len(g.raw):
                            raise ValueError("duplicate retained index")
                yield (seed,ident,bits,hx),pols,v[0]
            elif t not in ("D","S","R"):
                raise ValueError((t,path))


@dataclass
class Row:
    rank:int
    poly:int
    i:int
    y:int
    rhs:int
    mask:int
    direct:int


def prepare(n,cases,unrestricted):
    polys=[p for rank in RANKS for p in cases[rank]]
    allbases={p for g in polys for p in g.base}
    outside=[]
    if unrestricted:
        # Primes in any family's base may appear even where the U cofactor is one.
        for g in polys:
            for _,_,factors in g.raw:
                outside.append(tuple(p for p,e in factors if e%2 and p not in allbases))
        alive=iter(peel(outside))
    columns={-1:0}
    for g in polys:
        for idx,r,factors in g.raw:
            y=g.a*(idx-g.disp)+g.b
            d=gcd(y,n)
            if d==n:
                raise ValueError("zero left side modulo N")
            if unrestricted and not next(alive) and d==1:
                continue
            rhs=y*y-g.k*n
            if rhs%g.a or (rhs//g.a)%r:
                raise ValueError("inconsistent polynomial residual")
            mask=int(rhs<0)
            for p,e in small_factors(rhs,r,g.base)+factors:
                if e%2:
                    mask ^= 1<<columns.setdefault(p,len(columns))
            g.rows.append(Row(g.rank,g.ordinal,idx,y,rhs,mask,d))
        g.raw.clear()


def programs(cases,unrestricted):
    for rank in RANKS:
        yield f"r{rank}",list(cases[rank]),(rank,)
    for ranks in ((1,2),RANKS):
        batches=zip_longest(*(cases[r] for r in ranks))
        yield "round"+"".join(map(str,ranks)),[p for batch in batches for p in batch if p],ranks
    for name,(prefix,ranks) in SHORT.items():
        if unrestricted and prefix>4:
            continue
        yield name,[g for r in ranks for g in cases[r][:prefix]]+cases[1],(*ranks,1)


class Kernel:
    def __init__(self):
        self.pivots={}
        self.rows=[]
        self.nullity=0

    def offer(self,n,row):
        if row.direct>1:
            return row.direct,[row]
        src=1<<len(self.rows)
        self.rows.append(row)
        mask=row.mask
        while mask:
            top=mask.bit_length()-1
            pivot=self.pivots.get(top)
            if pivot is None:
                self.pivots[top]=mask,src
                return None
            mask^=pivot[0]
            src^=pivot[1]
        self.nullity+=1
        support=[]
        x=sq=1
        while src:
            bit=src&-src
            r=self.rows[bit.bit_length()-1]
            support.append(r)
            x=x*r.y%n
            sq*=r.rhs
            src^=bit
        if sq<=0: raise ArithmeticError("negative alleged square")
        z=isqrt(sq)
        if z*z!=sq or (z*z-x*x)%n:
            raise ArithmeticError("inexact square congruence")
        for diff in (x-z,x+z):
            d=gcd(diff,n)
            if 1<d<n:
                return d,support
        return None


def replay(n,schedule,method):
    matrices={}
    scanned=0
    offered=0
    for order,g in enumerate(schedule,1):
        which=0 if method=="merged" else g.rank
        if which not in matrices:
            matrices[which]=Kernel()
        matrix=matrices[which]
        for row in g.rows:
            offered+=1
            split=matrix.offer(n,row)
            if split is None: continue
            d,support=split
            ranks=sorted({r.rank for r in support})
            return (order,g.rank,g.ordinal,row.i,scanned+row.i+1,scanned+g.length,
                    offered,sum(m.nullity for m in matrices.values()),min(d,n//d),max(d,n//d),
                    ",".join(map(str,ranks)),len(support),
                    ",".join(f"{r.rank}:{r.poly}:{r.i}" for r in support))
        scanned+=g.length
    return (0,0,0,-1,0,0,offered,sum(m.nullity for m in matrices.values()),0,0,"",0,"")


FIELDS=("seed id bits n_hex admission policy matrix available ranks_status "
        "schedule_polys schedule_positions first_batch first_rank first_rank_poly first_index "
        "positions_to_factor charged_through_poly matrix_rows_through_stop nullity_through_stop "
        "factor cofactor witness_ranks witness_size witness").split()


def run(trace_dir,seed,labels,dest,unrestricted):
    opts="-u4" if unrestricted else ""
    streams=[trace(trace_dir/f"{seed}-r{r}{opts}.txt",r,unrestricted) for r in RANKS]
    writer=csv.writer(dest,delimiter="\t",lineterminator="\n")
    writer.writerow(FIELDS)
    seen=set()
    for batch in zip_longest(*streams):
        if any(b is None for b in batch) or len({b[0] for b in batch})!=1:
            raise ValueError("inconsistent rank file ordering or length")
        header=batch[0][0]
        hx=header[3]
        n=int(hx,16)
        if header[0]!=seed or hx in seen or prod(labels[hx])!=n:
            raise ValueError("bad input identity")
        seen.add(hx)
        cases={r:b[1] for r,b in zip(RANKS,batch)}
        statuses={r:b[2] for r,b in zip(RANKS,batch)}
        mults=[pols[0].k for pols in cases.values() if pols]
        if len(set(mults))!=len(mults) or any(len({p.k for p in pols})>1 for pols in cases.values()):
            raise ValueError("duplicate or unstable multiplier identity")
        prepare(n,cases,unrestricted)
        for name,schedule,ranks in programs(cases,unrestricted):
            available=all(cases[r] for r in ranks)
            status=",".join(f"{r}:{statuses[r]}:{len(cases[r])}" for r in ranks)
            for method in ("merged","separate"):
                result=replay(n,schedule,method) if available else (0,0,0,-1,0,0,0,0,0,0,"",0,"")
                if result[0] and list(result[8:10])!=labels[hx]:
                    raise ArithmeticError("factor product or public label mismatch")
                writer.writerow([*header,"all-u4" if unrestricted else "retained",name,method,int(available),status,
                                 len(schedule),sum(p.length for p in schedule),*result])
        dest.flush()


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("trace_dir",type=Path)
    ap.add_argument("seed",type=int)
    ap.add_argument("labels",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("--unrestricted-four",action="store_true")
    o=ap.parse_args()
    with o.labels.open() as f:
        labels={r["n_hex"]:sorted((int(r["p_hex"],16),int(r["q_hex"],16))) for r in csv.DictReader(f,delimiter="\t")}
    with o.output.open("w") as d:
        run(o.trace_dir,o.seed,labels,d,o.unrestricted_four)
