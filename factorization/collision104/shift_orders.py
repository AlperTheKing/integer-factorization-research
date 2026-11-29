"""Prime-side certificates for the multiplicative and Lucas experiments."""
import argparse
import csv
from functools import lru_cache
from math import prod
from pathlib import Path
import re
import subprocess

RESULTS = Path(__file__).resolve().parents[1] / "results"
MANIFESTS = ("lp104-inputs.tsv", "hyper104-inputs.tsv", "collision104-inputs.tsv")


def read(name):
    with (RESULTS/name).open() as f:
        return list(csv.DictReader((s for s in f if not s.startswith("#")), delimiter="\t"))


def inputs(holdout=False):
    names=MANIFESTS+("collision104-collective-inputs.tsv","collision104-shift-inputs.tsv") if holdout else MANIFESTS
    for name in names:
        for row in read(name):
            if name in ("hyper104-inputs.tsv","collision104-collective-inputs.tsv") and row["panel"]!="ordinary":
                continue
            p,q,n=(int(row[f"{k}_hex"],16) for k in ("p","q","n"))
            assert p<q and p*q==n
            yield name,row.get("panel","ordinary"),p,q,n


def power(p, e, group):
    if group=="minus":
        return pow(2,e,p)==1
    # (1+4 sqrt(-3))/7 has norm 1 and trace 2/7.
    def mul(u,v):
        a,b=u; c,d=v
        return (a*c-3*b*d)%p, (a*d+b*c)%p
    a=pow(7,-1,p)
    point=(a,4*a%p)
    result=(1,0)
    while e:
        if e & 1:
            result=mul(result,point)
        e//=2
        point=mul(point,point)
    return result==(1,0)


def generate(gp):
    primes=sorted({s for _,_,p,q,_ in inputs(holdout=True) for s in (p,q)})
    queries=[]
    for p in primes:
        chi=1 if pow(-3,(p-1)//2,p)==1 else -1
        queries.extend([(p,"minus",p-1),(p,"lucas",p-chi)])
    lines=[]
    for p,group,m in queries:
        lines.append(f"{{my(f=factor({m}));print(isprime({p})*vecprod(apply(isprime,Vec(f[,1]))),\"|\",Vec(f[,1]),\"|\",Vec(f[,2]))}}")
    run=subprocess.run([gp,"-qf"],input="\n".join(lines)+"\n",capture_output=True,text=True,check=True)
    answers=run.stdout.splitlines()
    if run.stderr or len(answers)!=len(queries):
        raise RuntimeError(run.stderr or str(len(answers)))
    print("prime","group","group_bound","order","factorization_of_bound",sep="\t")
    for (p,group,m),row in zip(queries,answers):
        proven,fs,es=row.split("|")
        factors=list(zip(map(int,re.findall(r"\d+",fs)),map(int,re.findall(r"\d+",es))))
        assert proven=="1" and prod(l**e for l,e in factors)==m and power(p,m,group)
        d=m
        for l,e in factors:
            for _ in range(e):
                if not power(p,d//l,group):
                    break
                d//=l
        assert power(p,d,group) and all(not power(p,d//l,group) for l,e in factors if d%l==0)
        print(p,group,m,d,",".join(f"{l}^{e}" for l,e in factors),sep="\t")


@lru_cache(None)
def orders():
    return {(int(r["prime"]),r["group"]):int(r["order"]) for r in read("collision104-shift-orders.tsv")}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gp",default="gp")
    generate(ap.parse_args().gp)
