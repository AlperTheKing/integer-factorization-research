"""Curve and point orders of fixed Suyama ECM parameters over certified prime fields."""
import argparse
import csv
from fractions import Fraction
from functools import cache
from math import gcd
from pathlib import Path
from local_groups import invariants
from local_orders import B1, M, EllipticPari, character, scalar, stage

SIGMAS=tuple(map(Fraction,(*range(6,14),"9/4")))


@cache
def setup(sigma):
    u=sigma*sigma-5
    v=4*sigma
    if not u*v: raise ArithmeticError("singular rational input")
    a=(v-u)**3*(3*u+v)/(4*u**3*v)-2
    x=(u/v)**3
    b=x*(x*x+a*x+1)
    return a,x,b


def reduced(value,p):
    return value.numerator*pow(value.denominator,-1,p)%p


def evaluate(sigma,p,seen):
    a,x,b=setup(sigma)
    if (a.denominator*x.denominator*b.denominator)%p==0: return "denominator",None
    aa,xx,bb=[reduced(v,p) for v in (a,x,b)]
    if not (aa*aa-4)%p: return "singular_curve",None
    if not bb: return "singular_point_model",None
    if bb!=xx*(xx**2+aa*xx+1)%p: raise ArithmeticError("incorrect rational reduction")
    j=256*pow(aa*aa-3,3,p)*pow(aa*aa-4,-1,p)%p
    if aa in seen[0] or j in seen[1]: return "duplicate_curve",None
    return "ok",(aa,xx,bb,j)


def rational_certificate(pari,sigma):
    a,x,b=setup(sigma)
    eq=f"ellinit([0,{a*b},0,{b*b},0])"
    return pari.integer(f"ellorder({eq},[{b*x},{b*b}])")


def run(pari,labels,groups,orders,proof):
    wg=csv.writer(groups,delimiter="\t",lineterminator="\n")
    wo=csv.writer(orders,delimiter="\t",lineterminator="\n")
    wp=csv.writer(proof,delimiter="\t",lineterminator="\n")
    wg.writerow("prime A legendre n1 n2 A_mod_p status sigma_used j_mod_p".split())
    wo.writerow(("seed id bits n_hex factor_index prime A sigma_used status A_mod_p x_mod_p sign card order "
                 "order_factors residual64 s1_X64 s1_Z64 stride_X64 stride_Z64 cross64 "
                 "residual128 s1_X128 s1_Z128 stride_X128 stride_Z128 cross128").split())
    wp.writerow("A A_over_Q x_over_Q B_over_Q rational_ellorder witness_prime witness_point_order".split())
    cases=[r for r in labels if int(r["seed"]) in (105211,105223) and int(r["id"])<33]
    if len(cases)!=66: raise ValueError("missing public cases")
    rational_orders={sigma:rational_certificate(pari,sigma) for sigma in SIGMAS}
    witnesses={}
    seen_fields=set()
    for r in cases:
        pq=[int(r[k],16) for k in ("p_hex","q_hex")]
        if pq[0]*pq[1]!=int(r["n_hex"],16): raise ValueError("wrong public labels")
        for index,p in enumerate(pq):
            if p in seen_fields or not pari.integer(f"isprime({p})"): raise ValueError("invalid public prime")
            seen_fields.add(p)
            nonres=2
            while character(nonres,p)!=-1: nonres+=1
            seen=(set(),set())
            # Never substitute another requested parameter as a fallback.
            spare=14
            for sigma in SIGMAS:
                status,data=evaluate(sigma,p,seen)
                used=sigma
                while data is None:
                    used=Fraction(spare)
                    spare+=1
                    if spare>1024: raise ValueError("no working recorded fallback")
                    _,data=evaluate(used,p,seen)
                a,x,b,j=data
                seen[0].add(a)
                seen[1].add(j)
                if used!=sigma: status="fallback_"+status
                factors={}
                for sign,d in ((1,1),(-1,nonres)):
                    h,e=invariants(pari,a,p,d)
                    factors[sign]=(h,e)
                    wg.writerow([p,"s"+str(sigma),sign,h,e,a,status,str(used),j])
                if sum(h*e for h,e in factors.values())!=2*(p+1):
                    raise ValueError("incompatible pair of twist orders")
                sign=character(b,p)
                h,e=factors[sign]
                card=h*e
                if card%12: raise ValueError("Suyama torsion expectation failed")
                curve=f"ellinit([0,{a*b%p},0,{b*b%p},0],{p})"
                o=pari.integer(f"ellorder({curve},[{b*x%p},{b*b%p}],{card})")
                a24=(a+2)*pow(4,-1,p)%p
                if not o or e%o or scalar(x,o,p,a24)[1]!=0: raise ValueError("incorrect point order")
                fac=pari.factors(o)
                if any(not scalar(x,o//ell,p,a24)[1] for ell,_ in fac):
                    raise ValueError("point order is not minimal")
                if used not in rational_orders: rational_orders[used]=rational_certificate(pari,used)
                if o>12 and used not in witnesses: witnesses[used]=(p,o)
                flags=[]
                for bound in B1:
                    flags.extend([o//gcd(M[bound],o),*stage(x,p,a24,o,bound,True)])
                wo.writerow([*(r[k] for k in ("seed","id","bits","n_hex")),index,p,"s"+str(sigma),
                             str(used),status,a,x,sign,card,o,",".join(f"{l}^{v}" for l,v in fac),*flags])
    for sigma,ord_q in rational_orders.items():
        if ord_q!=0 or sigma not in witnesses:
            raise ValueError(f"positive-rank certificate missing for sigma={sigma}")
        a,x,b=setup(sigma)
        wp.writerow(["s"+str(sigma),a,x,b,ord_q,*witnesses[sigma]])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ("libpari","inputs","output"): ap.add_argument(arg,type=Path)
    args=ap.parse_args()
    pari=EllipticPari(args.libpari)
    try:
        args.output.mkdir(parents=True,exist_ok=True)
        with (args.inputs.open() as labels,(args.output/"suyama_groups.tsv").open("w") as groups,
              (args.output/"suyama_orders.tsv").open("w") as orders,
              (args.output/"suyama_rational.tsv").open("w") as proof):
            run(pari,csv.DictReader(labels,delimiter="\t"),groups,orders,proof)
    finally:
        pari.lib.pari_close()
