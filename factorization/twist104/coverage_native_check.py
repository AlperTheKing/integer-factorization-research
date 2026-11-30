"""Cross-check native ECM event traces, Kummer endpoints and free integer-start coverage."""
import argparse
import csv
from collections import Counter,defaultdict
from fractions import Fraction
from math import gcd
from pathlib import Path
from coverage import STAGE1,direct,ladder,choices

STAGES={"setup":1,"s1_z":2,"s1_x":2,"stride_z":3,"stride_x":3,
        "normalize_z":4,"collision":5,"s1_global":0,"miss":0}


def check_point(p,q,observed,pred):
    for ell in (p,q):
        x,z=observed
        X,Z=pred
        if not (x%ell or z%ell) or not (X%ell or Z%ell) or (x*Z-X*z)%ell:
            raise ArithmeticError("native Kummer endpoint disagrees in a prime field")


def check(path,orders,summary):
    panels=defaultdict(dict)
    counts=defaultdict(Counter)
    covered=set()
    with path.open() as f:
        for r in csv.DictReader(f,delimiter="\t"):
            seed,b=int(r["seed"]),int(r["B1"])
            hx=r["n_hex"];n=int(hx,16)
            p,q=(int(r[name],16) for name in ("p_hex","q_hex"))
            if p*q!=n or p==q:raise ValueError("bad prime labels")
            A=int(r["A"]);x=Fraction(int(r["num"]),int(r["den"]))
            k=hx,b,A,x
            if k in covered:raise ValueError("duplicate point")
            covered.add(k)
            reference=orders.get(k)
            e,d=reference if reference else direct(n,A,x,STAGE1[b])
            if STAGES[e]!=int(r["stage"]) or d!=int(r["hit_hex"],16):
                raise ArithmeticError((k,e,d,r["stage"],r["hit_hex"]))
            c=counts[seed,b];c["points"]+=1;c["events"]+=bool(d)
            a24=(A+2)*pow(4,-1,n)%n
            if r["qvalid"]=="1":
                Q=ladder((x.numerator%n,x.denominator%n),STAGE1[b],a24,n)
                check_point(p,q,tuple(int(r[t],16) for t in ("qx_hex","qz_hex")),Q)
                c["stage1_endpoints"]+=1
                if r["svalid"]=="1":
                    S=ladder(Q,30,a24,n)
                    check_point(p,q,tuple(int(r[t],16) for t in ("sx_hex","sz_hex")),S)
                    c["stride_endpoints"]+=1
            elif r["svalid"]=="1":raise ValueError("missing recorded stage-one endpoint")
            panels[seed,b,hx][A,x]=d
    for (seed,b,hx),point in panels.items():
        c=counts[seed,b]
        methods=choices(int(hx,16))
        c["inputs"]+=1
        c["oracle_integer"]+=any(point[5,Fraction(x)] for x in range(2,32))
        for method in ("base2","opposite","same","table","rational_fixed","rational3","integer3","rational4","integer4","curve9"):
            c[method]+=any(point[k] for k in methods[method])
    for (seed,b),c in sorted(counts.items()):
        summary.writerow([seed,b,*[c[k] for k in FIELDS[2:]]])
    return covered


FIELDS=("seed B1 inputs points events stage1_endpoints stride_endpoints base2 opposite same table rational_fixed "
        "rational3 integer3 rational4 integer4 curve9 oracle_integer").split()


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for t in ("coverage","diagnostic_points","fresh_points","output"):ap.add_argument(t,type=Path)
    o=ap.parse_args()
    with o.coverage.open() as f:
        ref={(r["n_hex"],int(r["B1"]),int(r["A"]),Fraction(r["x"])):(r["event"],int(r["divisor"]))
             for r in csv.DictReader(f,delimiter="\t")}
    with o.output.open("w") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n");w.writerow(FIELDS)
        if check(o.diagnostic_points,ref,w)!=set(ref):raise ValueError("incomplete diagnostic point check")
        if check(o.fresh_points,{},w)&set(ref):raise ValueError("fresh and diagnostic products overlap")
