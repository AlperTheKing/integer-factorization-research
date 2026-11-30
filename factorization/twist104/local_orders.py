"""Certify local Montgomery-twist cardinalities, point orders, and ECM endpoint identities."""
import argparse
import csv
import ctypes as ct
from fractions import Fraction
from math import gcd, lcm
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"allrelations104"))
from trace_check_atoms import Pari

B1=(64,128)
M={b:lcm(*range(1,b+1)) for b in B1}
BABIES=(1,7,11,13)
GIANTS=range(2,52)
FIELDS=("seed id bits n_hex factor_index prime A x sign card order order_factors x_mod_p half_x "
        "s1_X64 s1_Z64 stride_X64 stride_Z64 cross64 "
        "s1_X128 s1_Z128 stride_X128 stride_Z128 cross128").split()


class EllipticPari(Pari):
    def __init__(self,path):
        super().__init__(path)
        self.lib.gp_read_str.argtypes=[ct.c_char_p]
        self.lib.gp_read_str.restype=ct.c_void_p

    def text(self, expr):
        lib=self.lib
        before=lib.get_avma()
        try:
            ptr=lib.GENtostr(lib.gp_read_str(expr.encode("ascii")))
            try: return ct.string_at(ptr).decode("ascii")
            finally: lib.pari_free(ptr)
        finally: lib.set_avma(before)

    def integer(self,expr):
        return int(self.text(expr))


def character(v,p):
    z=pow(v%p,(p-1)//2,p)
    return -1 if z==p-1 else z


def scalar(x,m,p,a24):
    """Integer x-only Montgomery ladder returning an (X:Z) pair."""
    if m==0 or x is None: return (1,0)
    if x==0: return (0,1) if m%2 else (1,0)
    u,z,r,s=1,0,x,1
    for bit in bin(m)[2:]:
        a,b=(u+z)%p,(u-z)%p
        c,d=(r+s)%p,(r-s)%p
        da,cb=d*a%p,c*b%p
        plus,minus=(da+cb)**2%p,x*(da-cb)**2%p
        if bit=="0":
            aa,bb=a*a%p,b*b%p
            diff=(aa-bb)%p
            u,z,r,s=aa*bb%p,diff*(bb+a24*diff)%p,plus,minus
        else:
            cc,dd=c*c%p,d*d%p
            diff=(cc-dd)%p
            u,z,r,s=plus,minus,cc*dd%p,diff*(dd+a24*diff)%p
    if u==0 and z==0: raise ValueError("indeterminate Montgomery coordinate")
    return u,z


def affine(xz,p):
    x,z=xz
    return x*pow(z,-1,p)%p if z else None


def stage(x,p,a24,order,bound,full_grid):
    m=M[bound]
    o=order//gcd(order,m)
    x1,z1=scalar(x,m,p,a24)
    if (z1==0)!=(o==1): raise ValueError("stage-1 infinity disagrees with order")
    xshort=affine((x1,z1),p)
    x30,z30=scalar(xshort,30,p,a24)
    if (z30==0)!=(30%o==0): raise ValueError("stride infinity disagrees with order")
    hits=sum((30*i-j)%o==0 or (30*i+j)%o==0 for i in GIANTS for j in BABIES)
    if full_grid:
        babies=[scalar(xshort,j,p,a24) for j in BABIES]
        xstride=affine((x30,z30),p)
        for i in GIANTS:
            xx,zz=scalar(xstride,i,p,a24)
            for j,(bx,bz) in zip(BABIES,babies):
                collision=(xx*bz-zz*bx)%p==0
                if collision!=((30*i-j)%o==0 or (30*i+j)%o==0):
                    raise ValueError("stage-2 Kummer collision disagrees with order")
    return [int(x1==0),int(z1==0),int(x30==0),int(z30==0),hits]


def trace_card(pari,a,p,d):
    return pari.integer(f"ellcard(ellinit([0,{a*d%p},0,{d*d%p},0],{p}))")


def derive(pari,metadata,p,a,xs,writers):
    if not pari.integer(f"isprime({p})") or (a*a-4)%p==0: raise ValueError("bad test field/curve")
    a24=(a+2)*pow(4,-1,p)%p
    twist=2
    while character(twist,p)!=-1: twist+=1
    cards={1:trace_card(pari,a,p,1),-1:trace_card(pari,a,p,twist)}
    if sum(cards.values())!=2*(p+1) or (cards[1]-(p+1))**2>4*p:
        raise ValueError("twist counts or Hasse bound")
    card_factors={s:pari.factors(v) for s,v in cards.items()}
    for raw in xs:
        f=Fraction(raw)
        x=f.numerator*pow(f.denominator,-1,p)%p
        fx=x*(x*(x+a)+1)%p
        s=character(fx,p)
        # B=f(x) realizes (x,1) without a modular square root. If f=0,
        # (x,0) on B=1 is rational two-torsion.
        d=fx or 1
        k=s or 1
        X,Y=d*x%p,(d*d%p if fx else 0)
        aa,bb=a*d%p,d*d%p
        if (Y*Y-X**3-aa*X*X-bb*X)%p: raise ValueError("wrong general-B isomorphism")
        curve=f"ellinit([0,{aa},0,{bb},0],{p})"
        o=pari.integer(f"ellorder({curve},[{X},{Y}],{cards[k]})")
        if o<1 or cards[k]%o or scalar(x,o,p,a24)[1]!=0: raise ValueError("wrong point order")
        rem=o
        factors=[]
        for ell,_ in card_factors[k]:
            e=0
            while rem%ell==0:
                rem//=ell
                e+=1
            if e:
                factors.append((ell,e))
                if scalar(x,o//ell,p,a24)[1]==0: raise ValueError("nonminimal order")
        if rem!=1: raise ValueError("incomplete cardinality factorization")
        half=affine(scalar(x,o//2,p,a24),p) if o%2==0 else None
        if o%2==0 and (half is None or half*(half**2+a*half+1)%p):
            raise ValueError("half-order point is not two-torsion")
        flags=[]
        for bound in B1:
            flags.extend(stage(x,p,a24,o,bound,True))
        text=",".join(f"{ell}^{e}" for ell,e in factors) or "-"
        dest=writers[int(f<0)]
        dest.writerow([*metadata,p,a,str(f),s,cards[k],o,text,x,half if half is not None else "-",*flags])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("libpari","inputs","orders","rationals"): ap.add_argument(key,type=Path)
    args=ap.parse_args()
    pari=EllipticPari(args.libpari)
    try:
        with args.inputs.open() as src,args.orders.open("w") as ints,args.rationals.open("w") as rats:
            writers=[csv.writer(f,delimiter="\t",lineterminator="\n") for f in (ints,rats)]
            for w in writers: w.writerow(FIELDS)
            tested=0
            for row in csv.DictReader(src,delimiter="\t"):
                seed,idn=int(row["seed"]),int(row["id"])
                if seed not in (105211,105223) or idn>32: continue
                p,q=[int(row[f],16) for f in ("p_hex","q_hex")]
                if p*q!=int(row["n_hex"],16): raise ValueError("incorrect public labels")
                meta=[row[k] for k in ("seed","id","bits","n_hex")]
                for index,prime in enumerate((p,q)):
                    derive(pari,[*meta,index],prime,5,[*range(2,32),"-24/5",-3,-2],writers)
                    derive(pari,[*meta,index],prime,9,[2],writers)
                tested+=1
            if tested!=66: raise ValueError("incomplete panel")
    finally:
        pari.lib.pari_close()
