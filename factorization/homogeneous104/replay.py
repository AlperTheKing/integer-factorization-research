"""Square-dependency replay of primitive homogeneous forms; every allocated slot is charged."""
import argparse
import csv
import sys
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass,field
from math import gcd,prod
from pathlib import Path

HERE=Path(__file__).resolve().parent
# The multi-multiplier replay has a module called replay.py too. Import explicitly.
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location("multiplier_replay",HERE.parent/"multimult104"/"replay.py")
multi=module_from_spec(spec)
sys.modules[spec.name]=multi
spec.loader.exec_module(multi)
from prefix_verify import small_factors
from oracle_unrestricted import peel

RULES=("smooth","one","two","unrestricted")
DEPTHS=(1,4,8,16)
LIMIT=1<<20


@dataclass
class Band:
    poly:int
    v:int
    slots:int
    intervals:tuple
    a:int
    b:int
    k:int
    base:tuple
    raw:list=field(default_factory=list)
    rows:list=field(default_factory=list)
    indices:list=field(default_factory=list)
    keys:list=field(default_factory=list)
    counts:list=field(default_factory=lambda:[0]*4)


@dataclass
class Row:
    rank:int
    poly:int
    i:int
    u:int
    y:int
    rhs:int
    mask:int
    direct:int
    degree:int


def cases(path):
    with path.open() as stream:
        for line in stream:
            t,*v=line.split()
            if t=="I":
                seed,ident,bits=map(int,v[:3]); hx=v[3]
                groups=[];poly=0
            elif t=="P":
                length,disp,a,b,k,ev,pmax,*fb=map(int,v)
                base=tuple(sorted(fb))
                poly+=1
            elif t=="V":
                den,slots,nb,*ints=map(int,v)
                if len(ints)!=nb*2: raise ValueError("bad V interval list")
                intervals=tuple(zip(ints[::2],ints[1::2]))
                if sum(span for _,span in intervals)!=slots:
                    raise ValueError("overlapping or incomplete reported strips")
                g=Band(poly,den,slots,intervals,a,b,k,base)
                groups.append(g)
            elif t=="H":
                slot,u,*fs=map(int,v)
                if len(fs)%2: raise ValueError("incomplete factorization")
                g.raw.append((slot,u,tuple(zip(fs[::2],fs[1::2]))))
            elif t=="C":
                den,slots,count=map(int,v)
                if (g.v,g.slots,len(g.raw))!=(den,slots,count): raise ValueError("bad C totals")
                all_u=(u for lo,size in g.intervals for u in range(lo,lo+size))
                truth=[(i,u) for i,u in enumerate(all_u) if gcd(u,den)==1]
                if truth!=[(slot,u) for slot,u,fs in g.raw]:
                    raise ValueError("primitive omission, order or coordinates mismatch")
            elif t=="Z":
                if [(g.poly,g.v) for g in groups]!=[(p,v) for p in range(1,5) for v in range(1,17)]:
                    raise ValueError("incomplete polynomial or denominator stream")
                yield (seed,ident,bits,hx),groups
            else: raise ValueError(t)


def prepare(n,groups):
    base_union={p for g in groups for p in g.base}
    outside=[tuple(p for p,e in fs if p not in base_union and e%2)
             for g in groups for _,_,fs in g.raw]
    alive=iter(peel(outside))
    cols={-1:0}
    for g in groups:
        for i,u,fs in g.raw:
            degree=min(3,sum(e for p,e in fs)) if all(p<LIMIT for p,e in fs) else 3
            for d in range(degree,4):
                g.counts[d]+=1
            y=g.a*u+g.b*g.v
            unit=gcd(y,n)
            if unit==n: raise ArithmeticError("direct zero residue")
            common=gcd(y,g.v)
            g.keys.append((abs(y)//common,g.v//common))
            g.indices.append(i)
            keep=next(alive)
            if not keep and unit==1: continue
            rhs=y*y-g.k*n*g.v*g.v
            r=prod(p**e for p,e in fs)
            if rhs%(g.a*r): raise ArithmeticError("homogeneous cofactor does not divide Q")
            mask=int(rhs<0)
            for p,e in small_factors(rhs,r,g.base)+fs:
                if e%2:
                    mask ^= 1<<cols.setdefault(p,len(cols))
            g.rows.append(Row(g.v,g.poly,i,u,y,rhs,mask,unit,degree))
        g.raw.clear()


def schedule_stats(schedule):
    known=set()
    total=primitive=0
    counts=[0]*4
    for g in schedule:
        total+=g.slots;primitive+=len(g.keys);known.update(g.keys)
        for d in range(4):
            counts[d]+=g.counts[d]
    return total,primitive,primitive-len(known),counts


def solve(n,schedule,degree,merged):
    kernels={}
    scanned=primitive=0
    for batch,g in enumerate(schedule,1):
        bucket=0 if merged else g.v
        if bucket not in kernels: kernels[bucket]=multi.Kernel()
        for row in g.rows:
            if row.degree>degree: continue
            answer=kernels[bucket].offer(n,row)
            if answer is None:continue
            d,support=answer
            return [batch,g.poly,g.v,row.u,row.i,scanned+row.i+1,primitive+bisect_right(g.indices,row.i),
                    min(d,n//d),max(d,n//d),len(support),len({r.rank for r in support}),
                    ",".join(f"{r.poly}:{r.rank}:{r.u}:{r.i}" for r in support)]
        scanned+=g.slots;primitive+=len(g.indices)
    return [0,0,0,"",-1,0,0,0,0,0,0,""]


def smooth_controls(path):
    # Find the first productive smooth-only v=1 dependency, or establish the
    # complete counted horizon when the historical native trajectory ends.
    out={}
    for line in path.open():
        t,*v=line.split()
        if t=="I":
            hx=v[3];n=int(hx,16);prefix=length=0
            pol=0;hit=0;kernel=multi.Kernel();cols={-1:0}
        elif t=="P":
            prefix+=length
            length,disp,a,b,k,ev,pmax,*fb=map(int,v)
            pol+=1
        elif t=="R" and not hit and v[1]=="1":
            i=int(v[0])
            y=a*(i-disp)+b;rhs=y*y-k*n
            mask=int(rhs<0)
            for p,e in small_factors(rhs,1,fb):
                if e%2: mask ^= 1<<cols.setdefault(p,len(cols))
            row=Row(1,pol,i,i-disp,y,rhs,mask,gcd(y,n),0)
            pair=kernel.offer(n,row)
            if pair: hit=prefix+i+1
        elif t=="Z":out[hx]=(hit,prefix+length)
    return out


FIELDS=("seed id bits n_hex polynomials max_v admission matrix allocated_slots primitive "
        "duplicate_rational_keys eligible first_band first_poly first_v first_u first_slot "
        "positions_to_factor primitive_to_factor factor cofactor witness_size witness_denominators witness "
        "native_first_position native_checked_positions native_solved_same_budget").split()


def run(source,labels,controls,dest):
    w=csv.writer(dest,delimiter="\t",lineterminator="\n")
    w.writerow(FIELDS);seen=set()
    for hdr,groups in cases(source):
        hx=hdr[3];n=int(hx,16)
        if prod(labels[hx])!=n or hx in seen: raise ValueError("invalid input labels")
        seen.add(hx)
        prepare(n,groups)
        for count in (1,4):
            for hi in DEPTHS:
                schedule=[g for g in groups if g.poly<=count and g.v<=hi]
                allocated,prim,dupes,admitted=schedule_stats(schedule)
                for d,rule in enumerate(RULES):
                    npos,nhorizon=controls[hx,rule]
                    if not npos and nhorizon<allocated:
                        raise ValueError((hx,rule,"historical control lacks requested horizon",nhorizon,allocated))
                    for m,merged in (("merged",True),("separate",False)):
                        rec=solve(n,schedule,d,merged)
                        if rec[0] and list(rec[7:9])!=labels[hx]:
                            raise ArithmeticError("unexpected gcd factors")
                        if hi==1 and (rec[5] or 0)!=(npos if 0<npos<=allocated else 0):
                            raise ArithmeticError("v=1 disagrees with established stopping point")
                        w.writerow([*hdr,count,hi,rule,m,allocated,prim,dupes,admitted[d],*rec,
                                    npos,nhorizon,int(0<npos<=allocated)])
        dest.flush()
    if seen!={h for h,m in controls}: raise ValueError("missing input for controls")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ("stream","historical_expanded","bounded","unrestricted","manifest","output"):
        ap.add_argument(arg,type=Path)
    o=ap.parse_args()
    controls={(h,"smooth"):bounds for h,bounds in smooth_controls(o.historical_expanded).items()}
    with o.bounded.open() as f:
        for r in csv.DictReader(f,delimiter="\t"):
            if r["method"] in ("one","two"):
                controls[r["n_hex"],r["method"]]=int(r["positions_to_factor"]),int(r["positions"])
    with o.unrestricted.open() as f:
        for r in csv.DictReader(f,delimiter="\t"):
            controls[r["n_hex"],"unrestricted"]=int(r["positions_to_factor"]),int(r["checked_positions"])
    with o.manifest.open() as f:
        labels={r["n_hex"]:sorted((int(r["p_hex"],16),int(r["q_hex"],16))) for r in csv.DictReader(f,delimiter="\t")}
    with o.output.open("w") as f:
        run(o.stream,labels,controls,f)
