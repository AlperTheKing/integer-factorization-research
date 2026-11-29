"""Export or independently verify a mixed CFRAC/MPQS factor certificate."""
import argparse
import csv
from math import gcd,isqrt,prod
from pathlib import Path
from bench_report import records
from fusion import cf_rows,native_bases,trace_cases


def check(rows):
    n,={int(r["n_hex"],16) for r in rows}
    assert {r["source"] for r in rows}=={"CF","MPQS"}
    x=1
    norms=[]
    for row in rows:
        root,norm=int(row["root_hex"],16),int(row["signed_norm"])
        assert root*root%n==norm%n
        x=x*root%n
        norms.append(norm)
    z=prod(norms)
    y=isqrt(z)
    assert y*y==z
    d=gcd(x-y,n)
    assert 1<d<n and d*(n//d)==n
    return n,d,n//d


def generate(args):
    # First 104-bit input of the first seed. All selected policies already have full-panel results.
    ref,=[r for r in records(args.results) if (r["seed"],r["id"],r["family"],r["cf_steps"])==
          ("104471","32","half","16384")]
    n=int(ref["n_hex"],16)
    with args.trace.open() as f:
        at,=next(attempts for mod,attempts in trace_cases(f) if mod==n)
    sources=[]
    for step,row,factors in cf_rows(n,int(ref["k"]),native_bases(args.trace)[n][0],True):
        sources.append(("CF",step,row,factors))
    for row in at.rows:
        if row.accepted:
            factors=list(row.base)
            if row.rest>1:
                factors.append((row.rest,1))
            sources.append(("MPQS",row.poly,row,factors))
    pivots={}
    seen=set()
    for idx,(_,pos,row,factors) in enumerate(sources):
        key=(row.y%n,row.value)
        if key in seen:
            continue
        seen.add(key)
        columns={p for p,e in factors if e%2}
        mask=1<<idx
        while columns:
            top=max(columns)
            if top not in pivots:
                pivots[top]=columns,mask
                break
            support,witness=pivots[top]
            columns=columns^support
            mask^=witness
        if columns:
            continue
        chosen=[sources[i] for i in range(mask.bit_length()) if (mask>>i)&1]
        z=prod(r.value for _,_,r,_ in chosen)
        y=isqrt(z)
        assert y*y==z
        x=prod(r.y for _,_,r,_ in chosen)%n
        if gcd(x-y,n) in (1,n):
            continue
        assert pos==int(ref["first_polynomial"])
        rows=[dict(n_hex=f"{n:x}",source=kind,step_or_polynomial=j,root_hex=f"{r.y%n:x}",
                   signed_norm=r.value) for kind,j,r,_ in chosen]
        check(rows)
        with args.witness.open("w") as out:
            writer=csv.DictWriter(out,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        return
    raise ValueError("missing mixed factor")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="mode",required=True)
    gen=sub.add_parser("generate")
    for name in ("trace","results","witness"):
        gen.add_argument(name,type=Path)
    verify=sub.add_parser("check")
    verify.add_argument("witness",type=Path)
    args=ap.parse_args()
    if args.mode=="generate":
        generate(args)
    rows=list(records(args.witness))
    n,d,q=check(rows)
    print(f"{n} = {min(d,q)} * {max(d,q)}")
    print("CF rows",sum(r["source"]=="CF" for r in rows),"MPQS rows",sum(r["source"]=="MPQS" for r in rows))


if __name__=="__main__":
    main()
