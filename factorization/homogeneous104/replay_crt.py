"""Independently certify all finite homogeneous prefix decisions by the two CRT signs."""
import argparse
import csv
from collections import Counter
from math import gcd,prod
from pathlib import Path
from replay import cases,RULES,DEPTHS,LIMIT
from prefix_verify import small_factors
from unrestricted_oracle import signature


def signatures(n,p,q,groups):
    cp,cq=signature(p),signature(q)
    union={p for g in groups for p in g.base}
    counts=Counter()
    for g in groups:
        for _,_,fs in g.raw:
            counts.update(a for a,e in fs if e&1 and a not in union)
    cols={}
    for g in groups:
        for i,u,fs in g.raw:
            if any(e&1 and a not in union and counts[a]==1 for a,e in fs):continue
            y=g.a*u+g.b*g.v
            if gcd(y,n)!=1:raise ValueError("requires unit left sides")
            rhs=y*y-g.k*n*g.v**2
            neg=int(rhs<0)
            r=prod(p**e for p,e in fs)
            factors=small_factors(rhs,r,g.base)+fs
            value=cp(y,neg,factors)^cq(y,neg,factors)
            for atom,e in (((-1,neg),)+factors):
                if e%2:
                    value ^= 1<<cols.setdefault(atom,len(cols)+1)
            level=sum(e for p,e in fs) if all(p<LIMIT for p,e in fs) else 3
            g.rows.append((i,u,value,min(level,3)))
        g.raw.clear()


def first(groups,d,shared):
    pos=0; allbases={}
    for g in groups:
        pivots=allbases.setdefault(0 if shared else g.v,{})
        for i,u,value,degree in g.rows:
            if degree>d:continue
            while value>1:
                key=value.bit_length()-1
                prev=pivots.get(key)
                if prev is None:
                    pivots[key]=value
                    break
                value ^= prev
            if value==1:return (g.poly,g.v,str(u),i,pos+i+1)
        pos+=g.slots
    return 0,0,"",-1,0


def run(stream,labels,ledger,out):
    read={}
    for r in ledger:
        key=r["n_hex"],int(r["polynomials"]),int(r["max_v"]),r["admission"],r["matrix"]
        read[key]=(int(r["first_poly"]),int(r["first_v"]),r["first_u"],
                   int(r["first_slot"]),int(r["positions_to_factor"]))
    w=csv.writer(out,delimiter="\t",lineterminator="\n")
    w.writerow("seed n_hex boundaries_checked productive_boundaries".split())
    for hdr,groups in cases(stream):
        hx=hdr[3];n=int(hx,16);p,q=labels[hx]
        if p*q!=n:raise ArithmeticError("bad independent labels")
        signatures(n,p,q,groups)
        checked=hits=0
        for count in (1,4):
            for hi in DEPTHS:
                visits=[g for g in groups if g.poly<=count and g.v<=hi]
                for d,rule in enumerate(RULES):
                    for method,merged in (("merged",True),("separate",False)):
                        key=hx,count,hi,rule,method
                        actual=first(visits,d,merged)
                        if actual!=read.pop(key):
                            raise ArithmeticError((key,actual))
                        hits+=bool(actual[0]);checked+=1
        w.writerow((hdr[0],hx,checked,hits));out.flush()
    if read:raise ValueError("uncertified ledger entries")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("stream","manifest","ledger","output"):ap.add_argument(name,type=Path)
    o=ap.parse_args()
    with o.manifest.open() as f:
        labels={r["n_hex"]:(int(r["p_hex"],16),int(r["q_hex"],16)) for r in csv.DictReader(f,delimiter="\t")}
    with o.ledger.open() as f,o.output.open("w") as out:
        run(o.stream,labels,csv.DictReader(f,delimiter="\t"),out)
