"""Reconstruct all physical slots, signed norms and external cofactors independently."""
import argparse
from collections import Counter
import csv
from io import StringIO
from math import gcd, isqrt, prod
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"allrelations104"))
from trace_check_atoms import Pari
from geometry import bands


def require(ok, why):
    if not ok: raise ValueError(why)


def verify(stream, old, pari, check_all=False):
    records=[]
    checked_inputs=set()
    for line in stream:
        tag,*fields=line.split()
        if tag=="I":
            seed,ident,bits,hx=fields
            n=int(hx,16)
            stats=Counter()
            pol=0
            require(hx not in checked_inputs, "repeated input")
        elif tag=="P":
            if pol: require(next_denominator==17,"incomplete denominator sequence")
            pol+=1
            next_denominator=1
            length,disp,a,b,k,_,_,*fb=map(int,fields)
            c,rem=divmod(b*b-k*n,a)
            require(rem==0, "nonintegral constant")
            base=set(fb)
            product=prod(base)
        elif tag=="V":
            v,slots,nb,*edges=map(int,fields)
            require(v==next_denominator,"duplicate, reordered or omitted denominator")
            next_denominator+=1
            expected=bands(n,k,a,b,length,disp,v)
            require(len(edges)==2*nb and expected==list(zip(edges[::2],edges[1::2])),
                    "band start differs from independent arithmetic")
            coordinates=[u for lo,width in expected for u in range(lo,lo+width)]
            require(len(coordinates)==len(set(coordinates))==slots,"wrong number of physical slots")
            primitive=[i for i,u in enumerate(coordinates) if gcd(u,v)==1]
            sampled=set(primitive) if check_all else set()
            if primitive:
                sampled.update([primitive[0],primitive[-1],primitive[(n+4051*pol+1543*v)%len(primitive)]])
            stats["bands"]+=nb
            stats["slots"]+=slots
            if v==1: stats["affine_rows"]+=slots
            for i in primitive:
                u=coordinates[i]
                rec,j,u_text,*raw=next(stream).split()
                require(rec=="H" and int(j)==i and int(u_text)==u and len(raw)%2==0,
                        "missing primitive row or position mismatch")
                if v==1 and old is not None:
                    require(next(old).split()==["U",str(i),*raw],"affine factorization differs")
                terms=list(zip(map(int,raw[::2]),map(int,raw[1::2])))
                require(all(p>=2 and e>0 and p not in base for p,e in terms) and
                        all(l[0]<r[0] for l,r in zip(terms,terms[1:])),"invalid external factors")
                y=a*u+b*v
                q,remainder=divmod(y*y-k*n*v*v,a)
                require(not remainder and q and q==a*u*u+2*b*u*v+c*v*v,"invalid signed norm")
                rest,mod=divmod(abs(q),prod(p**e for p,e in terms))
                require(not mod,"external cofactor does not divide norm")
                bound=product
                while rest>1:
                    bound=gcd(bound,rest)
                    require(bound>1,"omitted an external prime")
                    rest//=bound
                stats["primitive"]+=1
                stats["negative"]+=q<0
                if i in sampled:
                    checked=[(p,e) for p,e in pari.factors(abs(q)) if p not in base]
                    require(terms==checked,"complete PARI factorization disagrees")
                    stats["pari_rows"]+=1
            footer=next(stream).split()
            require(footer==["C",str(v),str(slots),str(len(primitive))],"incorrect status counts")
            continue
        elif tag=="Z":
            require(pol==4 and next_denominator==17 and fields==["2"],"wrong polynomial horizon")
            records.append((seed,ident,bits,hx,stats))
            checked_inputs.add(hx)
        else: raise ValueError(tag)
        if old is not None:
            require(next(old)==line,"affine trajectory differs")
    require(old is None or next(old,None) is None,"extra affine suffix")
    return records


def fixtures(exe,pari):
    # First form exercises p|A and p|v. Second has overlapping/adjacent root
    # bands and a leading coefficient larger than twice the approximated root.
    # Both include negative coordinates, odd widths and smooth residuals.
    text=""
    for ident,(n,a,b,ln,disp) in enumerate(((73,3,1,15,6),(137,101,6,17,9))):
        text+=f"I 0 {ident} {n.bit_length()} {n:x}\n"
        for _ in range(4):
            text+=f"P {ln} {disp} {a} {b} 1 0 17 2 3 5 7 11 13 17 {a if a!=3 else 19}\n"
        text+="Z solved\n"
    result=subprocess.run([str(exe.resolve())],input=text,stdout=subprocess.PIPE,text=True,check=True)
    rows=verify(StringIO(result.stdout),None,pari,True)
    return sum(r[-1]["primitive"] for r in rows)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("libpari","stream","affine"): ap.add_argument(key,type=Path)
    ap.add_argument("--fixtures",type=Path)
    args=ap.parse_args()
    pari=Pari(args.libpari)
    try:
        if args.fixtures:
            print(f"synthetic primitive checks: {fixtures(args.fixtures,pari)}",file=sys.stderr)
        with args.stream.open() as stream,args.affine.open() as old:
            rows=verify(stream,old,pari)
        if len(rows)!=33: raise ValueError("public panel incomplete")
        writer=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
        keys=["bands","slots","primitive","affine_rows","negative","pari_rows"]
        writer.writerow(["seed","id","bits","n_hex",*keys])
        for *metadata,stats in rows:
            writer.writerow([*metadata,*(stats[k] for k in keys)])
    finally:
        pari.lib.pari_close()
