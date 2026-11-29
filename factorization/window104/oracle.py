"""Replay equal-size spatial windows on a fixed sequence of quadratic polynomials."""
import argparse
import csv
from math import isqrt
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.append(str(HERE.parent/"adic104"))
from oracle_replay import Matrix, parity

DENOM=(2,4,8)
FAMILIES=("norm","centre","outer","block-centre","alternating","twins")
RULES=[("full",1)]+[(name,d) for d in DENOM for name in FAMILIES]
COLUMNS="seed id bits n_hex rule denominator horizon_polys full_positions selected_positions smooth partial first_factor_poly charged_polys charged_positions".split()


def norm_ranks(length,disp,a,b,kn):
    order=sorted(range(length),key=lambda i: abs((a*(i-disp)+b)**2-kn))
    ranks=[0]*length
    for j,i in enumerate(order):
        ranks[i]=j
    return ranks


def block_windows(length,disp,a,b,kn,pol,d):
    nblocks=length//64
    w=max(1,nblocks//d)
    root=isqrt(kn)
    def start(sign,size):
        shift=root if sign==1 else -root-(root*root<kn) if sign==-1 else 0
        block=(a*(disp-32*size+32)-b+shift)//(64*a)
        return max(0,min(block,nblocks-size))
    left=(nblocks-w)//2
    single=start(-1 if pol%2 else 1,w)
    first=w//2
    if first:
        neg=start(-1,first)
        pos=start(1,w-first)
    if not first:
        twins=((single,single+w),)
    elif neg+first>pos:
        mid=start(0,w)
        twins=((mid,mid+w),)
    else:
        twins=((neg,neg+first),(pos,pos+w-first))
    return (((left,left+w),),((single,single+w),),twins)


def windows(index,ranks,length,blocks):
    yield 0
    outer_dist=min(index,length-1-index)
    for j,d in enumerate(DENOM):
        width=length//d
        start=(length-width)//2
        if ranks[index]<width:
            yield len(FAMILIES)*j+1
        if start<=index<start+width:
            yield len(FAMILIES)*j+2
        if outer_dist<width//2:
            yield len(FAMILIES)*j+3
        for c,intervals in enumerate(blocks[j]):
            if any(first<=index//64<last for first,last in intervals):
                yield len(FAMILIES)*j+4+c


def replay(stream,out,expected):
    writer=csv.writer(out,delimiter="\t",lineterminator="\n")
    writer.writerow(COLUMNS)
    finished=set()
    for line in stream:
        tag,*fields=line.split()
        if tag=="I":
            seed,ident,bits=map(int,fields[:3])
            hx=fields[3]
            if hx in finished or hx not in expected: raise ValueError("invalid manifest")
            n=int(hx,16)
            pol=total=0
            columns={}
            matrices=[Matrix(n) for _ in RULES]
            counts=[[0,0] for _ in RULES]
            prefix_positions=[0]*len(RULES)
            selections=[0]*len(RULES)
        elif tag=="P":
            length,disp,a,b,k,ev,pmax,*fb=map(int,fields)
            if length%16 or a<=0: raise ValueError("odd spatial budget or invalid A")
            pol+=1
            total+=length
            kn=k*n
            ranks=norm_ranks(length,disp,a,b,kn)
            blocks=[block_windows(length,disp,a,b,kn,pol,d) for d in DENOM]
            for j,(name,d) in enumerate(RULES):
                size=length//d if name in ("full","norm","centre","outer") else 64*max(1,length//64//d)
                selections[j]+=size
                if not matrices[j].first:
                    prefix_positions[j]+=size
        elif tag=="R":
            idx,rem,flags=map(int,fields)
            if idx<0 or idx>=length or not (rem==1 or pmax<rem<1048576): raise ValueError("invalid trace")
            y=abs(a*(idx-disp)+b)
            rhs=y*y-kn
            if rhs%a: raise ValueError("invalid polynomial")
            mask=parity(rhs,rem,fb,columns)
            for j in windows(idx,ranks,length,blocks):
                counts[j][rem!=1]+=1
                matrices[j].insert(y,rhs,rem,mask,pol)
        elif tag=="Z":
            if fields!=["2"]: raise ValueError("unsolved native trace")
            for j,(name,d) in enumerate(RULES):
                first=matrices[j].first
                writer.writerow([seed,ident,bits,hx,name,d,pol,total,selections[j],*counts[j],first,
                                 first or pol,prefix_positions[j]])
            base=expected[hx]
            if (pol,total,*counts[0],matrices[0].first)!=tuple(int(base[k]) for k in
                  ("polys","positions","smooth","partial","first_factor_poly")): raise ValueError("full replay mismatch")
            finished.add(hx)
        elif tag!="K": raise ValueError("unexpected trace record")
    if finished!=set(expected): raise ValueError("incomplete panel")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("trace","reference","output"): ap.add_argument(name,type=Path)
    args=ap.parse_args()
    with args.reference.open() as f:
        ref={r["n_hex"]:r for r in csv.DictReader(f,delimiter="\t") if r["method"]=="all_eligible"}
    with args.trace.open() as src,args.output.open("w") as out:
        replay(src,out,ref)
