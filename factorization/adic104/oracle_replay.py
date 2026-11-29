"""Verify native residuals and replay independently checked square congruences."""
import argparse
import csv
from math import gcd, isqrt
from pathlib import Path


NAMES = ["retained", "evaluated", "stock_rank", "squares31", "powers31",
         "powers97", "odd_all", "exact2_odd_all", "native_odd", "add_only_both", "native_both", "residual_rank", "all_eligible"]


class Matrix:
    """Pair equal unfactored residuals, then eliminate parity rows over GF(2)."""
    def __init__(self, n):
        self.n = n
        self.seen = set()
        self.partial = {}
        self.pivots = {}
        self.rows = []
        self.first = 0

    def insert(self, y, rhs, residual, mask, pol):
        if self.first or y in self.seen:
            return
        self.seen.add(y)
        if residual != 1:
            previous = self.partial.get(residual)
            if previous is None:
                self.partial[residual] = (y,rhs,mask)
                return
            y0,r0,v0 = previous
            y = y*y0 % self.n
            rhs *= r0
            mask ^= v0
        support = 1 << len(self.rows)
        self.rows.append((y,rhs))
        while mask:
            key = mask.bit_length()-1
            pivot = self.pivots.get(key)
            if pivot is None:
                self.pivots[key] = (mask,support)
                return
            mask ^= pivot[0]
            support ^= pivot[1]
        yprod=rhsprod=1
        while support:
            bit = support & -support
            left,right = self.rows[bit.bit_length()-1]
            yprod = yprod*left % self.n
            rhsprod *= right
            support ^= bit
        if rhsprod<0:
            raise ValueError("negative square from dependency")
        root = isqrt(rhsprod)
        if root*root != rhsprod or (yprod*yprod-root*root)%self.n:
            raise ValueError("invalid square congruence")
        factor = gcd(yprod-root,self.n)
        if 1<factor<self.n:
            self.first = pol


def parity(rhs, residual, fb, columns):
    if rhs%residual:
        raise ValueError("reported residual fails to divide relation")
    v=abs(rhs)//residual
    mask=int(rhs<0)
    for p in fb:
        if v==1:
            break
        if v%p==0:
            bit = 1<<columns.setdefault(p,len(columns)+1)
            while v%p==0:
                mask ^= bit
                v //= p
    if v!=1:
        raise ValueError("residual is missing a prime divisor")
    return mask


def run(raw, out):
    fields=["seed","id","bits","n_hex","method","positions","polys","budget",
            "smooth","partial","first_factor_poly","native_status"]
    writer=csv.DictWriter(out,fields,delimiter="\t",lineterminator="\n")
    writer.writeheader()
    rows={}
    fb=[]
    pol=0
    def flush():
        if not rows:
            return
        for i,(residual,flags,retained) in rows.items():
            y=abs(a*(i-disp)+b)
            rhs=y*y-k*n
            mask=parity(rhs,residual,fb,cols)
            for j,use in enumerate([retained]+[bool(flags & (1<<h)) for h in range(11)]+[True]):
                if use:
                    counts[j][int(residual!=1)] += 1
                    matrices[j].insert(y,rhs,residual,mask,pol)
        rows.clear()
    for line in raw:
        tag,*values=line.split()
        if tag=="I":
            seed,ident,bits=map(int,values[:3])
            hx=values[3]
            n=int(hx,16)
            cols={}
            counts=[[0,0] for _ in NAMES]
            matrices=[Matrix(n) for _ in NAMES]
            pol=total=budget=0
        elif tag=="P":
            flush()
            length,disp,a,b,k,ev,pmax,*fb=map(int,values)
            if len(set(fb))!=len(fb):
                raise ValueError("duplicate base prime")
            pol+=1
            total+=length
            budget+=ev
        elif tag=="R":
            i,rem,flags=map(int,values)
            if i in rows or not (rem==1 or pmax<rem<1048576):
                raise ValueError("invalid oracle position or residual")
            rows[i]=[rem,flags,False]
        elif tag=="K":
            i,rem=map(int,values)
            if i not in rows or rows[i][0]!=rem or not rows[i][1]&1 or rows[i][2]:
                raise ValueError(f"native/independent residue mismatch for {hx} polynomial {pol} index {i}")
            rows[i][2]=True
        elif tag=="Z":
            flush()
            status=int(values[0])
            for j,method in enumerate(NAMES):
                w=dict(zip(fields,[seed,ident,bits,hx,method,total,pol,budget,*counts[j],matrices[j].first,status]))
                writer.writerow(w)
        else:
            raise ValueError(tag)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace",type=Path)
    parser.add_argument("output",type=Path)
    opts=parser.parse_args()
    with opts.trace.open() as src, opts.output.open("w") as dest:
        run(src,dest)
