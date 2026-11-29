"""Validate exact Fermat stops and summarize complete service timing on the fresh CRT corpus."""
import argparse
from collections import Counter
from math import isqrt
from pathlib import Path
from statistics import mean, median

from bench_report import records, ratio_interval
from crt_bench_inputs import PANELS, SEEDS

CAPS=(65536,1048576,16777216)
FAMILIES=("wheel","stride","crt-local-sort","crt-local-index","crt-scaled-sort","crt-scaled-index","crt-periodic")
NAMES=("classical-MPQS","stock-MPQS","FLINT","PARI")+tuple(f"{f}-{t}" for t in CAPS for f in FAMILIES)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest",type=Path)
    ap.add_argument("timing",type=Path)
    args=ap.parse_args()
    cases={int(r["n_hex"],16):r for r in records(args.manifest)}
    assert Counter((int(r["seed"]),r["panel"],int(r["bits"])) for r in cases.values())=={
        (s,p,b):1 for s in SEEDS for p in PANELS for b in range(72,105)}
    obs={}
    for r in records(args.timing):
        n,m=int(r["n_hex"],16),int(r["method"])
        label=cases[n]
        p,q=(int(label[k],16) for k in ("p_hex","q_hex"))
        assert all(label[k]==r[k] for k in ("seed","id","bits","panel"))
        assert p<q and p*q==n and n.bit_length()==int(r["bits"])
        at=p+q-1-isqrt(4*n-1)
        assert at==int(label["target_offset"])
        assert (n,m) not in obs and 0<=m<len(NAMES)
        d,k,offset=int(r["divisor_hex"],16),int(r["hit_k"]),int(r["offset"])
        hit=m>=4 and at<CAPS[(m-4)//7]
        assert (d in (p,q) and k==1 and offset==at) if hit else (d==k==0 and offset==2**32-1), (n,m,d,k,at,offset)
        samples=[list(map(int,r[f].split(","))) for f in ("wall_ns","cpu_ns")]
        assert all(len(a)==4 and min(a)>0 for a in samples)
        ctr=tuple(int(r[k]) for k in ("survivors","roots","blocks","left","right"))
        obs[n,m]=(median(samples[0])/1000,median(samples[1])/1000,hit,*ctr)
    assert len(obs)==198*25
    groups=[("all",list(cases))]
    for p in PANELS:
        ns=[n for n,r in cases.items() if r["panel"]==p]
        groups.append((p,ns))
        groups.extend((f"{p}-{s}",[n for n in ns if int(cases[n]["seed"])==s]) for s in SEEDS)
        groups.extend((f"{p}-{lo}-{hi}",[n for n in ns if lo<=int(cases[n]["bits"])<=hi])
                      for lo,hi in ((72,79),(80,87),(88,95),(96,104)))
    print("# Wall and CPU in microseconds, equal-weight means of the per-input medians; all 4158 bounded decisions checked independently.")
    print("group","policy","inputs","stage_hits","wall_us","cpu_us","mpqs_over_method","survivors","roots","blocks","left","right",sep="\t")
    for label,ns in groups:
        av=[mean(obs[n,m][0] for n in ns) for m in range(25)]
        for m,name in enumerate(NAMES):
            print(label,name,len(ns),sum(obs[n,m][2] for n in ns),f"{av[m]:.3f}",f"{mean(obs[n,m][1] for n in ns):.3f}",
                  f"{av[0]/av[m]:.4f}",*(sum(obs[n,m][i] for n in ns) for i in range(3,8)),sep="\t")
        if label!="all" and not any(label==p or label==f"{p}-{s}" for p in PANELS for s in SEEDS):
            continue
        for j,cap in enumerate(CAPS):
            st=4+j*len(FAMILIES)
            crt=min(range(st+2,st+7),key=av.__getitem__)
            local=min((st+2,st+3),key=av.__getitem__)
            wh=min((st,st+1),key=av.__getitem__)
            for ref in (local,wh):
                lo,hi=ratio_interval([obs[n,ref][0] for n in ns],[obs[n,crt][0] for n in ns])
                print("# paired",label,cap,NAMES[ref],NAMES[crt],f"{av[ref]/av[crt]:.4f}",f"{lo:.4f}",f"{hi:.4f}",sep="\t")

if __name__=="__main__":
    main()
