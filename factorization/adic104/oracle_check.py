"""Independent certificate of earliest productive polynomial and interval spot checks."""
import argparse
import csv
from math import gcd
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"subsum104"))
from unrestricted_oracle import signature


def table(path):
    with path.open() as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")),delimiter="\t"))


def run(trace,manifest,baseline,policies,out):
    labels={r["n_hex"]:(int(r["p_hex"],16),int(r["q_hex"],16)) for r in manifest}
    controls={r["n_hex"]:r for r in baseline if r["method"]=="base0"}
    stops={r["n_hex"]:int(r["first_factor_poly"]) for r in policies if r["method"]=="all_eligible"}
    writer=csv.writer(out,delimiter="\t",lineterminator="\n")
    writer.writerow("seed id bits n_hex attempts positions eligible duplicate_y nonunit_y direct_samples first_factor_poly".split())

    def check_sample():
        if not pol:
            return 0
        # Direct trial division of every base prime, independent of residue-class enumeration.
        # Probe positives and negatives at reproducible indices inside each interval.
        oracle_points={i:rem for i,rem in sampled.items()}
        for pos in list(oracle_points):
            x=pos-disp
            value=(a*x+b)**2-k*n
            if value%a:
                raise ValueError("invalid exact polynomial")
            co=abs(value)//a
            for p in fb:
                while co%p==0:
                    co//=p
            expected=co if co==1 or pmax<co<1048576 else 0
            if oracle_points[pos]!=expected:
                raise ValueError("sampled residual disagrees")
        return len(sampled)

    for line in trace:
        tag,*fields=line.split()
        if tag=="I":
            seed,ident,bits=map(int,fields[:3])
            hx=fields[-1]
            n=int(hx,16)
            p,q=labels[hx]
            if n!=p*q or p==q: raise ValueError("invalid independent labels")
            charp,charq=signature(p),signature(q)
            pivots={}
            columns={}
            seen={}
            bases=set()
            mult=set()
            pol=first=total=budget=eligible=dups=nonunit=sample_count=0
        elif tag=="P":
            sample_count+=check_sample()
            length,disp,a,b,k,ev,pmax,*fb=map(int,fields)
            pol+=1
            total+=length
            budget+=ev
            bases.add(frozenset(fb))
            mult.add(k)
            # Deterministic additive step across each polynomial.
            start=(n+pol*4051)%length
            sampled={(start+j*1543)%length:0 for j in range(8)}
        elif tag=="R":
            pos,rem,_=map(int,fields)
            if pos in sampled:
                sampled[pos]=rem
            y=abs(a*(pos-disp)+b)
            eligible+=1
            if gcd(y,n)!=1:
                nonunit+=1
                raise ValueError("nonunit requires its own direct gcd")
            if y in seen:
                dups+=1
                if seen[y]!=(k,rem):
                    raise ValueError("a duplicate left side changed its relation")
            seen[y]=(k,rem)
            if first:  # Later rows cannot lower this independently measured arrival.
                continue
            rhs=y*y-k*n
            if rhs%rem: raise ValueError("invalid opaque residual")
            left=abs(rhs)//rem
            exps=[]
            for ell in fb:
                if left==1: break
                e=0
                while left%ell==0:
                    left//=ell
                    e+=1
                if e: exps.append((ell,e))
            if left!=1: raise ValueError("incorrect formal square product")
            if rem!=1: exps.append((rem,1))
            character=charp(y,rhs<0,exps)^charq(y,rhs<0,exps)
            mask=character
            for atom,e in ([(-1,1)] if rhs<0 else [])+exps:
                if e%2:
                    mask^=1<<columns.setdefault(atom,len(columns)+1)
            while mask>1:
                top=mask.bit_length()-1
                if top not in pivots:
                    pivots[top]=mask
                    break
                mask^=pivots[top]
            else:
                if mask: first=pol
        elif tag=="Z":
            sample_count+=check_sample()
            r=controls[hx]
            native=tuple(int(r[c]) for c in ("attempts","polys","positions","survivors"))
            if len(bases)!=1 or len(mult)!=1 or native!=(1,pol,total,budget) or first!=stops[hx] or first<1:
                raise ValueError(f"independent prefix mismatch for {hx}")
            writer.writerow([seed,ident,bits,hx,native[0],total,eligible,dups,nonunit,sample_count,first])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("trace","manifest","baseline","policies","out"):
        ap.add_argument(key,type=Path)
    args=ap.parse_args()
    with args.trace.open() as src, args.out.open("w") as output:
        run(src,table(args.manifest),table(args.baseline),table(args.policies),output)
