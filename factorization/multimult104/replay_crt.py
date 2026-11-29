"""Independently verify all first hit positions and censored prefixes via CRT signs."""
import argparse
import csv
import sys
from collections import Counter
from itertools import zip_longest
from pathlib import Path

from replay import RANKS, programs, trace
from prefix_verify import small_factors
from unrestricted_oracle import signature


def prepare_signs(n,p,q,cases):
    cp,cq=signature(p),signature(q)
    polys=[g for rank in RANKS for g in cases[rank]]
    # Single-pass pruning only; columns appearing inside ANY base are protected.
    union={a for g in polys for a in g.base}
    freq=Counter()
    for g in polys:
        for _,_,fs in g.raw:
            freq.update(p for p,e in fs if e&1 and p not in union)
    cols={}
    for g in polys:
        for i,r,fs in g.raw:
            if any(e&1 and p not in union and freq[p]==1 for p,e in fs):
                continue
            y=g.a*(i-g.disp)+g.b
            rhs=y*y-g.k*n
            factors=small_factors(rhs,r,g.base)+fs
            neg=int(rhs<0)
            mask=cp(y,neg,factors)^cq(y,neg,factors)
            for atom,e in (((-1,neg),)+factors):
                if e%2:
                    mask ^= 1<<cols.setdefault(atom,len(cols)+1)
            g.rows.append((i,mask))
        g.raw.clear()


def character_stop(schedule,merged):
    allbases={}
    spent=0
    for batch,g in enumerate(schedule,1):
        pivots=allbases.setdefault(0 if merged else g.rank,{})
        for i,value in g.rows:
            while value>1:
                top=value.bit_length()-1
                if top not in pivots:
                    pivots[top]=value
                    break
                value^=pivots[top]
            if value==1:
                return (batch,g.rank,g.ordinal,i,spent+i+1)
        spent+=g.length
    return (0,0,0,-1,0)


def check(folder,seed,certified,ledger,out,full):
    marks=("first_batch","first_rank","first_rank_poly","first_index","positions_to_factor")
    expect={(r["n_hex"],r["policy"],r["matrix"]):tuple(int(r[k]) for k in marks) for r in ledger}
    found=set()
    w=csv.writer(out,delimiter="\t",lineterminator="\n")
    w.writerow(("seed","n_hex","admission","policies_per_matrix","boundaries_checked","productive_boundaries"))
    traces=[trace(folder/f"{seed}-r{r}{'-u4' if full else ''}.txt",r,full) for r in RANKS]
    for batch in zip_longest(*traces):
        if any(case is None for case in batch) or len({e[0] for e in batch})!=1:
            raise ValueError("rank order mismatch")
        hx=batch[0][0][3]
        p,q=certified[hx]
        if p*q!=int(hx,16): raise ValueError("wrong CRT modulus")
        cases={r:e[1] for r,e in zip(RANKS,batch)}
        prepare_signs(p*q,p,q,cases)
        total=hits=0
        for name,sched,ranks in programs(cases,full):
            for key in ("merged","separate"):
                code=(hx,name,key)
                if code in found: raise ValueError("duplicate boundary")
                found.add(code)
                current=character_stop(sched,key=="merged") if all(cases[r] for r in ranks) else (0,0,0,-1,0)
                if current!=expect[code]:
                    raise ArithmeticError((code,current,expect[code]))
                total+=1;hits+=bool(current[0])
        w.writerow([seed,hx,"all-u4" if full else "retained",total//2,total,hits])
        out.flush()
    if found!=set(expect): raise ValueError("missing boundary")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("trace_dir",type=Path)
    ap.add_argument("seed",type=int)
    ap.add_argument("manifest",type=Path)
    ap.add_argument("ledger",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("--unrestricted-four",action="store_true")
    o=ap.parse_args()
    with o.manifest.open() as f:
        labels={r["n_hex"]:(int(r["p_hex"],16),int(r["q_hex"],16)) for r in csv.DictReader(f,delimiter="\t")}
    with o.ledger.open() as f,o.output.open("w") as d:
        check(o.trace_dir,o.seed,labels,csv.DictReader(f,delimiter="\t"),d,o.unrestricted_four)
