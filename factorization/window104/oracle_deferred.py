"""Defer complementary half-intervals within a polynomial batch and recover exact factors."""
import argparse
import csv
from math import gcd,isqrt
from pathlib import Path
import sys

sys.dont_write_bytecode=True
from oracle import block_windows,parity
from oracle_report import rows

BATCHES=(1,4,16,64)
MODES=[("full",1)]+[(shape,g) for g in BATCHES for shape in ("left","twins")]


class FactorMatrix:
    """Eliminate full rows and first-occurrence pairs, retaining square-root provenance."""
    def __init__(self,n):
        self.n=n
        self.seen=set()
        self.partials={}
        self.pivots={}
        self.rows=[]

    def insert(self,y,rhs,rem,mask):
        if y in self.seen: return 0
        self.seen.add(y)
        if rem>1:
            old=self.partials.get(rem)
            if old is None:
                self.partials[rem]=(y,rhs,mask)
                return 0
            other,other_rhs,other_mask=old
            y=y*other%self.n
            rhs*=other_rhs
            mask^=other_mask
        support=1<<len(self.rows)
        self.rows.append((y,rhs))
        while mask:
            top=mask.bit_length()-1
            pivot=self.pivots.get(top)
            if pivot is None:
                self.pivots[top]=(mask,support)
                return 0
            mask^=pivot[0]
            support^=pivot[1]
        side=square=1
        while support:
            bit=support&-support
            z,r=self.rows[bit.bit_length()-1]
            side=side*z%self.n
            square*=r
            support^=bit
        if square<=0: raise ValueError("invalid signed dependency")
        root=isqrt(square)
        if root*root!=square or (side*side-square)%self.n:
            raise ValueError("invalid congruence of squares")
        d=gcd(side-root,self.n)
        return d if 1<d<self.n else 0


def schedule(polys,shape,g):
    for start in range(0,len(polys),g):
        group=polys[start:start+g]
        for h in ((0,) if shape=="full" else (1,0)):
            for delta,(length,entries) in enumerate(group):
                if shape=="full":
                    size=length
                    rows_in_segment=(r[0] for r in entries)
                else:
                    size=length//2
                    off=1 if shape=="left" else 2
                    rows_in_segment=(r[0] for r in entries if r[off]==h)
                yield start+delta+1,h,size,rows_in_segment


def run(trace,manifest,out,expected):
    labels={r["n_hex"]:(int(r["p_hex"],16),int(r["q_hex"],16)) for r in manifest}
    w=csv.writer(out,delimiter="\t",lineterminator="\n")
    w.writerow("seed id bits n_hex shape batch horizon_polys checked_positions checked_segments distinct_polys finish_poly primary factor_hex cofactor_hex".split())
    subjects=set()
    for line in trace:
        tag,*v=line.split()
        if tag=="I":
            seed,ident,bits=map(int,v[:3])
            hx=v[3]
            n=int(hx,16)
            if hx in subjects: raise ValueError("duplicate case")
            subjects.add(hx)
            polys=[]
            columns={}
        elif tag=="P":
            length,disp,a,b,k,ev,pmax,*fb=map(int,v)
            kn=k*n
            entries=[]
            polys.append((length,entries))
            twins=block_windows(length,disp,a,b,kn,len(polys),2)[2]
            if length%128 or sum(r-l for l,r in twins)*64!=length//2:
                raise ValueError("unequal cohort halves")
        elif tag=="R":
            idx,rem,_=map(int,v)
            y=abs(a*(idx-disp)+b)
            rhs=y*y-kn
            mask=parity(rhs,rem,fb,columns)
            entries.append(((y,rhs,rem,mask),idx<length//2,any(l<=idx//64<r for l,r in twins)))
        elif tag=="Z":
            if v!=["2"]: raise ValueError("invalid horizon")
            p,q=labels[hx]
            for shape,g in MODES:
                m=FactorMatrix(n)
                pos=visits=highest=factor=0
                for ordinal,phase,span,some in schedule(polys,shape,g):
                    pos+=span
                    highest=max(ordinal,highest)
                    visits+=1
                    for row in some:
                        factor=m.insert(*row)
                        if factor: break
                    if factor: break
                if not factor or sorted((factor,n//factor))!=[p,q] or n%factor:
                    raise ValueError("missing or mislabeled split")
                if shape=="full" and ordinal!=expected[hx]:
                    raise ValueError("baseline stopping discrepancy")
                w.writerow([seed,ident,bits,hx,shape,g,len(polys),pos,visits,highest,ordinal,phase,
                            f"{factor:x}",f"{n//factor:x}"])
        elif tag!="K": raise ValueError(tag)
    if subjects!=set(labels): raise ValueError("incomplete trace")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("trace","manifest","oracle","out"): ap.add_argument(k,type=Path)
    a=ap.parse_args()
    exp={r["n_hex"]:int(r["first_factor_poly"]) for r in rows(a.oracle) if r["rule"]=="full"}
    with a.trace.open() as src,a.out.open("w") as out:
        run(src,rows(a.manifest),out,exp)
