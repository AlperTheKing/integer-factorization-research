"""Independently verify window membership, censored indices and useful dependencies."""
import argparse
import csv
from math import floor,gcd,isqrt,sqrt
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"subsum104"))
from unrestricted_oracle import signature
from oracle_report import rows
from oracle import block_windows,norm_ranks

DENS=(2,4,8)
NAMES=("norm","centre","outer","block-centre","alternating","twins")


def norm_ranges(limit,length,base,a,kn):
    """Integral physical index intervals whose absolute numerator is at most limit."""
    if limit<0: return []
    l=max(0,kn-limit)
    h=isqrt(kn+limit)
    lo=isqrt(l)
    lo+=lo*lo<l
    runs=[]
    for lower,upper in ((lo,h),(-h,-max(lo,1))):
        start=max(0,-((base-lower)//a))
        end=min(length,(upper-base)//a+1)
        if start<end: runs.append((start,end))
    return runs


def rank_norm(x,length,base,a,kn):
    dist=abs((a*x+base)**2-kn)
    inward=norm_ranges(dist-1,length,base,a,kn)
    through=norm_ranges(dist,length,base,a,kn)
    prefix=lambda runs: sum(max(0,min(x,end)-start) for start,end in runs)
    return sum(end-start for start,end in inward)+prefix(through)-prefix(inward)


def check_ties():
    for length,disp in ((13,5),(32,16)):
        for a in (1,2,5):
            for b in (-9,0,7):
                for kn in (1,2,9,18,25,65,101):
                    ranks=norm_ranks(length,disp,a,b,kn)
                    if ranks!=[rank_norm(i,length,b-a*disp,a,kn) for i in range(length)]:
                        raise ValueError("exact quantile boundary or tie mismatch")


def geometric_sets(length,disp,a,b,kn,ordinal):
    """Use independent floating-point roots and native 64-slot block formulas."""
    neg=disp+(-sqrt(kn)-b)/a
    pos=disp+(sqrt(kn)-b)/a
    mid=disp-b/a
    total=length//64
    def rounded_interval(root,count):
        first=max(0,min(total-count,floor(root/64-count/2+0.5)))
        return (64*first,64*(first+count))
    policies={}
    for d in DENS:
        width=length//d
        policies["centre",d]=[((length-width)//2,(length+width)//2)]
        policies["outer",d]=[(0,width//2),(length-width//2,length)]
        w=max(1,total//d)
        start=(total-w)//2
        policies["block-centre",d]=[(64*start,64*(start+w))]
        alternate=rounded_interval(neg if ordinal%2 else pos,w)
        policies["alternating",d]=[alternate]
        single=w//2
        if not single:
            twins=[alternate]
        else:
            nwin=rounded_interval(neg,single)
            pwin=rounded_interval(pos,w-single)
            twins=[rounded_interval(mid,w)] if nwin[1]>pwin[0] else [nwin,pwin]
        policies["twins",d]=twins
    policies["full",1]=[(0,length)]
    return policies


class CharacterRank:
    def __init__(self):
        self.pivots={}
        self.smooth=0
        self.partial=0
        self.first=0
        self.positions=0
        self.charged=0

    def offer(self,mask,ordinal,rem):
        self.smooth+=rem==1
        self.partial+=rem!=1
        if self.first: return
        while mask>1:
            top=mask.bit_length()-1
            if top not in self.pivots:
                self.pivots[top]=mask
                return
            mask^=self.pivots[top]
        if mask: self.first=ordinal


def character_mask(y,rhs,rem,fb,columns,cp,cq):
    exps=[]
    left=abs(rhs)//rem
    for ell in fb:
        if left==1: break
        if left%ell: continue
        e=0
        while left%ell==0:
            left//=ell
            e+=1
        exps.append((ell,e))
    if left!=1: raise ValueError("mismatched residual")
    if rem!=1: exps.append((rem,1))
    mask=cp(y,rhs<0,exps)^cq(y,rhs<0,exps)
    for atom,e in ([(-1,1)] if rhs<0 else [])+exps:
        if e%2: mask^=1<<columns.setdefault(atom,len(columns)+1)
    return mask


def check(stream,manifest,reference,out):
    labels={r["n_hex"]:(int(r["p_hex"],16),int(r["q_hex"],16)) for r in manifest}
    results={(r["n_hex"],r["rule"],int(r["denominator"])):r for r in reference}
    written=set()
    w=csv.writer(out,delimiter="\t",lineterminator="\n")
    w.writerow("seed id bits n_hex polynomials positions eligible matches geometric_windows_checked".split())
    for line in stream:
        tag,*v=line.split()
        if tag=="I":
            seed,ident,bits=map(int,v[:3])
            hx=v[3]
            p,q=labels[hx]
            n=int(hx,16)
            if p*q!=n or p==q: raise ValueError("invalid reference factors")
            cp,cq=signature(p),signature(q)
            states={key:CharacterRank() for key in [("full",1)]+[(name,d) for name in NAMES for d in DENS]}
            poly=total=eligible=0
            columns={}
        elif tag=="P":
            length,disp,a,b,k,ev,pmax,*fb=map(int,v)
            total+=length
            poly+=1
            kn=k*n
            base=b-a*disp
            groups=geometric_sets(length,disp,a,b,kn,poly)
            for d in DENS:
                exact=block_windows(length,disp,a,b,kn,poly,d)
                for j,name in enumerate(("block-centre","alternating","twins")):
                    if [(64*l,64*r) for l,r in exact[j]]!=groups[name,d]:
                        raise ValueError("native real-root rounding disagrees with exact intervals")
            for (name,d),state in states.items():
                size=(length//d if name=="norm" else sum(r-l for l,r in groups[name,d]))
                state.positions+=size
                if not state.first:
                    state.charged+=size
        elif tag=="R":
            idx,rem,flags=map(int,v)
            y=abs(base+a*idx)
            rhs=y*y-kn
            if not 0<=idx<length or gcd(y,n)!=1 or rhs%rem:
                raise ValueError("invalid eligible row")
            eligible+=1
            rank=rank_norm(idx,length,base,a,kn)
            if not 0<=rank<length: raise ValueError("invalid norm rank")
            mask=character_mask(y,rhs,rem,fb,columns,cp,cq)
            for (name,d),state in states.items():
                use=rank<length//d if name=="norm" else any(l<=idx<r for l,r in groups[name,d])
                if use: state.offer(mask,poly,rem)
        elif tag=="Z":
            for (name,d),state in states.items():
                key=(hx,name,d)
                ref=results[key]
                values=(total,poly,state.positions,state.charged,state.smooth,state.partial,state.first)
                cols=("full_positions","horizon_polys","selected_positions","charged_positions","smooth","partial","first_factor_poly")
                if values!=tuple(int(ref[k]) for k in cols) or key in written:
                    raise ValueError((key,values,ref))
                written.add(key)
            w.writerow((seed,ident,bits,hx,poly,total,eligible,len(states),poly*3*len(DENS)))
        elif tag!="K": raise ValueError(tag)
    if written!=set(results) or len(written)!=132*(1+len(DENS)*len(NAMES)):
        raise ValueError("incomplete panel")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("trace","manifest","reference","output"): ap.add_argument(name,type=Path)
    args=ap.parse_args()
    check_ties()
    with args.trace.open() as src,args.output.open("w") as out:
        check(src,rows(args.manifest),rows(args.reference),out)
