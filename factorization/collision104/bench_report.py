"""Audit the native stage outcomes by independent arithmetic on the certified prime factors."""
import argparse
from collections import Counter
import csv
from math import gcd, isqrt
from pathlib import Path
from statistics import mean, median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cfrac104.bench_report import ratio_interval

PAIRS=sorted(((a,b) for a in range(1,9) for b in range(1,9) if gcd(a,b)==1),
             key=lambda ab:(ab[0]*ab[1],*ab))[:9]
STAGES=("product-1-128","product-1-2048","individual-9-128","block-9-128","product-9-128",
        "product-9-2048","geometric-1-128","geometric-1-2048","geometric-9-128","geometric-9-2048")
NAMES=("classical","stock","FLINT","PARI","filtered-bsgs","interval-128","interval-2048","form-128","form-2048",*STAGES)
SEEDS=(105011,105019)
PANELS=("ordinary","spread","near2","far2")


def rows(path):
    with path.open() as f:
        yield from csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t")


def collisions(n,p,q):
    lookups=[]
    for prime in (p,q):
        look={}
        x=1
        for j in range(2048):
            look.setdefault(x,[]).append(j)
            x=2*x%prime
        lookups.append(look)
    events=[]
    for a,b in PAIRS:
        start=isqrt(4*a*b*n-1)+1
        exp=a*n+b-start
        jp,jq=(set(table.get(pow(2,exp,v),[])) for table,v in zip(lookups,(p,q)))
        local={j:{p} for j in jp-jq}
        local.update((j,{q}) for j in jq-jp)
        for j in jp&jq:
            total=start+j
            rad=total*total-4*a*b*n
            root=isqrt(rad)
            if root*root==rad and (total-root)%2==0:
                possible={gcd((total-root)//2,n),gcd((total+root)//2,n)}&{p,q}
                if possible:
                    local[j]=possible
        events.append(local)
    return events


def predicted(name,n,p,q,events):
    base=isqrt(4*n-1)+1
    if name in NAMES[:4]:
        return set(),None,{}
    if name=="filtered-bsgs":
        return ({p,q} if p+q-base < 1<<24 else set()),None,{}
    limit=int(name.rsplit("-",1)[1])
    if name.startswith("form"):
        ok=0<=q-p-base+2<limit
        return ({p} if ok else set()),None,{}
    if name.startswith("interval"):
        c=isqrt(2*n)-isqrt(n)
        return {d for d in (p,q) if c-(limit+4)//5-1<=d<=c+2},None,{}
    pairs=int(name.split("-")[1])
    for i in range(pairs):
        hits={j:f for j,f in events[i].items() if j<limit}
        if hits:
            return set.union(*hits.values()),PAIRS[i],hits
    return set(),None,{}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs",type=Path); ap.add_argument("timing",type=Path)
    args=ap.parse_args()
    cases={}
    for r in rows(args.inputs):
        n,p,q=(int(r[k],16) for k in ("n_hex","p_hex","q_hex"))
        seed,i,bits=(int(r[k]) for k in ("seed","id","bits"))
        panel=r["panel"]
        assert n==p*q and 1<p<q and n.bit_length()==bits and n not in cases
        assert (i//5+72,("ordinary","ordinary","spread","near2","far2")[i%5])==(bits,panel)
        assert seed in SEEDS and bits in range(72,105)
        offset=p+q-1-isqrt(4*n-1)-2*(p-1)
        assert offset==int(r["alias_offset"])
        if panel=="near2": assert 0<=offset<128
        if panel=="far2": assert 128<=offset<2048
        if panel=="spread": assert 5*p<=q<=7*p
        cases[n]=(seed,i,bits,panel,p,q,collisions(n,p,q))
    assert Counter((r[0],r[1]) for r in cases.values())=={(s,i):1 for s in SEEDS for i in range(165)}
    data={}
    for r in rows(args.timing):
        n,name=int(r["n_hex"],16),r["method"]
        seed,i,b,panel,p,q,events=cases[n]
        assert (int(r["seed"]),int(r["id"]),int(r["bits"]),r["panel"])==(seed,i,b,panel)
        assert (n,name) not in data and name in NAMES
        d=int(r["divisor_hex"],16)
        possible,pair,hits=predicted(name,n,p,q,events)
        assert d in possible if possible else d==0,(n,name,d,possible)
        o=int(r["offset"])
        if name in STAGES:
            assert (int(r["hit_a"]),int(r["hit_b"]))==(pair or (0,0))
            if o!=2**32-1:
                assert d in hits[o]
            if name.startswith("individual") and d:
                assert o==min(hits)
        samples=[list(map(int,r[k].split(","))) for k in ("wall_ns","cpu_ns")]
        assert all(len(v)==4 and min(v)>0 for v in samples)
        data[n,name]=(*[median(v)/1000 for v in samples],int(d>0),*[int(r[k]) for k in ("pairs","terms","gcds","products","saturations","squares")])
    assert len(data)==len(cases)*len(NAMES)
    print("group","policy","inputs","hits","wall_us","cpu_us","classical_ratio","pairs","terms","gcds","products","saturations","squares",sep="\t")
    for panel in PANELS:
        every=[n for n,r in cases.items() if r[3]==panel]
        groups=[(panel,every),*((f"{panel}-{s}",[n for n in every if cases[n][0]==s]) for s in SEEDS)]
        groups.extend((f"{panel}-{lo}-{hi}",[n for n in every if lo<=cases[n][2]<=hi])
                      for lo,hi in ((72,79),(80,87),(88,95),(96,104)))
        for label,ns in groups:
            mus={name:mean(data[n,name][0] for n in ns) for name in NAMES}
            for name in NAMES:
                kk=[data[n,name] for n in ns]
                print(label,name,len(ns),sum(z[2] for z in kk),f"{mus[name]:.3f}",f"{mean(z[1] for z in kk):.3f}",
                      f"{mus['classical']/mus[name]:.5f}",*(sum(z[i] for z in kk) for i in range(3,9)),sep="\t")
            if label==panel:
                for ref,challenger in (("classical","product-1-128"),("classical","product-1-2048"),("individual-9-128","product-9-128"),
                                       ("block-9-128","product-9-128"),("product-9-128","geometric-9-128"),("product-9-2048","geometric-9-2048"),
                                       ("interval-128","product-1-128"),("form-128","product-1-128"),("interval-2048","product-1-2048"),("form-2048","product-1-2048")):
                    lo,hi=ratio_interval([data[n,ref][0] for n in ns],[data[n,challenger][0] for n in ns])
                    print("# paired",label,ref,challenger,f"{mus[ref]/mus[challenger]:.5f}",f"{lo:.5f}",f"{hi:.5f}",sep="\t")


if __name__=="__main__":
    main()
