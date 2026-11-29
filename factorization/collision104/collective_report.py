"""Independently audit collective modular collisions on the held-out inputs."""
import argparse
from collections import Counter
from math import gcd,isqrt
from pathlib import Path
from statistics import mean, median

from bench_report import rows,ratio_interval
from collective_inputs import PANELS,SEEDS

PAIRS=sorted(((a,b) for a in range(1,9) for b in range(1,9) if gcd(a,b)==1),
             key=lambda ab:(ab[0]*ab[1],*ab))
NAMES=("classical","stock","FLINT","PARI","filtered-bsgs","interval-16384","interval-65536",
       "separate-16384","separate-65536","collective-16384","collective-65536","scalar-16384")


def lookup(p):
    baby={}
    x=1
    for j in range(256):
        baby.setdefault(x,[]).append(j)
        x=x*2%p
    return baby,pow(x,-1,p)


def offsets(p,exp,table):
    baby,factor=table
    value=pow(2,exp,p)
    hits=set()
    for i in range(256):
        hits.update(256*i+t for t in baby.get(value,()))
        value=value*factor%p
    return hits


def reach(n,p,q):
    tables=[lookup(p),lookup(q)]
    events={}
    for a,b in PAIRS:
        start=isqrt(4*a*b*n-1)+1
        exp=a*n+b-start
        e,f=(offsets(x,exp,t) for x,t in zip((p,q),tables))
        allowed={j:{p} for j in e-f}
        allowed.update((j,{q}) for j in f-e)
        for j in e&f:
            v=start+j
            delta=v*v-4*a*b*n
            root=isqrt(delta)
            if root*root==delta and (v-root)%2==0:
                ds={gcd((v-root)//2,n),gcd((v+root)//2,n)} & {p,q}
                if ds:
                    allowed[j]=ds
        if allowed:
            events[a,b]=allowed
    return events


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs",type=Path); ap.add_argument("timing",type=Path)
    args=ap.parse_args()
    cases={}
    for r in rows(args.inputs):
        n,p,q=(int(r[k],16) for k in ("n_hex","p_hex","q_hex"))
        s,i,b=(int(r[k]) for k in ("seed","id","bits"))
        panel=r["panel"]
        assert n not in cases and 1<p<q and p*q==n and n.bit_length()==b
        assert s in SEEDS and (b,panel)==(72+i//3,PANELS[i%3]) and i in range(99)
        j=8*q+7*p-1-isqrt(224*n-1)-2*(p-1)
        assert int(r["alias_offset"])==j
        if panel=="short87": assert 0<=j<16384
        if panel=="long87": assert 16384<=j<65536
        events=reach(n,p,q)
        if panel!="ordinary":
            other=4*q+p-1-isqrt(16*n-1)-7*(p-1)//2
            cap=16384 if panel=="short87" else 65536
            assert 0<=other<cap
            residue=pow(2,(p-1)//2,p)==1
            assert residue==(p%8 in (1,7))
            if residue:
                assert p in events[(4,1)][other]
        cases[n]=(s,i,b,panel,p,q,events)
    assert Counter((r[0],r[1]) for r in cases.values())=={(s,i):1 for s in SEEDS for i in range(99)}
    data={}
    for r in rows(args.timing):
        n,m=int(r["n_hex"],16),r["method"]
        s,i,b,panel,p,q,events=cases[n]
        assert (int(r["seed"]),int(r["id"]),int(r["bits"]),r["panel"])==(s,i,b,panel)
        assert (n,m) not in data and m in NAMES
        d=int(r["divisor_hex"],16)
        if m in NAMES[:4]:
            allowed=set()
        elif m=="filtered-bsgs":
            allowed={p,q} if p+q-1-isqrt(4*n-1)<1<<24 else set()
        else:
            limit=int(m.rsplit("-",1)[1])
            if m.startswith("interval"):
                c=(isqrt(56*n)-isqrt(16*n))//5
                allowed={v for v in (p,q) if c-(limit+8)//9-2<=v<=c+3}
            else:
                sets={pair:{j:fs for j,fs in ds.items() if j<limit} for pair,ds in events.items()}
                sets={pair:ds for pair,ds in sets.items() if ds}
                labeled=(int(r["hit_a"]),int(r["hit_b"]))
                if d:
                    if labeled==(0,0):
                        assert m.startswith("collective")
                    else:
                        assert labeled in sets
                        if not m.startswith("collective"):
                            assert labeled==next(ab for ab in PAIRS if ab in sets)
                        sets={labeled:sets[labeled]}
                allowed={v for ds in sets.values() for factors in ds.values() for v in factors}
        assert d in allowed if allowed else d==0,(n,m,d,allowed)
        sample=[list(map(int,r[k].split(","))) for k in ("wall_ns","cpu_ns")]
        assert all(len(t)==4 and min(t)>0 for t in sample)
        counts=tuple(int(r[k]) for k in ("gcds","convolutions","scratch_bytes","terms","products"))
        data[n,m]=(*[median(t)/1000 for t in sample],int(d>0),*counts)
        if m=="separate-65536" and panel!="ordinary":
            pair=(int(r["hit_a"]),int(r["hit_b"]))
            assert pair==((4,1) if p%8 in (1,7) else (8,7))
    assert len(data)==len(cases)*len(NAMES)
    print("group","method","inputs","hits","wall_us","cpu_us","mpqs_ratio","gcds","convolutions","max_scratch_bytes","terms","products",sep="\t")
    for panel in PANELS:
        pool=[n for n,r in cases.items() if r[3]==panel]
        groups=[(panel,pool),*((f"{panel}-{s}",[n for n in pool if cases[n][0]==s]) for s in SEEDS)]
        for group,ns in groups:
            times={m:mean(data[n,m][0] for n in ns) for m in NAMES}
            for m in NAMES:
                samples=[data[n,m] for n in ns]
                print(group,m,len(ns),sum(t[2] for t in samples),f"{times[m]:.3f}",f"{mean(t[1] for t in samples):.3f}",
                      f"{times['classical']/times[m]:.5f}",sum(t[3] for t in samples),sum(t[4] for t in samples),
                      max(t[5] for t in samples),sum(t[6] for t in samples),sum(t[7] for t in samples),sep="\t")
            for limit in (16384,65536):
                m=f"collective-{limit}"
                for ref in (f"separate-{limit}",f"interval-{limit}","classical"):
                    lo,hi=ratio_interval([data[n,ref][0] for n in ns],[data[n,m][0] for n in ns])
                    print("# paired",group,ref,m,f"{times[ref]/times[m]:.5f}",f"{lo:.5f}",f"{hi:.5f}",sep="\t")


if __name__=="__main__":
    main()
