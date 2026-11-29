"""Validate blind schedules and summarize the preregistered three-period CRT holdout."""
import argparse
from collections import Counter
from math import isqrt
from pathlib import Path
from statistics import mean, median

from bench_report import records, ratio_interval
from crt_bench_inputs import PANELS

SEEDS=(104971,104981)
NAMES=("classical-MPQS","stock-MPQS","FLINT","PARI","short-wheel","short-stride",
       "long-stride","long-local-index","long-periodic","long-extra",
       "short-then-local-index","short-then-periodic","short-then-extra")
PAIRS=((8,9),(7,9),(11,12),(10,12),(7,10),(8,11),(9,12),(6,9),
       (0,9),(0,12),(5,12))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("timing",type=Path)
    args=parser.parse_args()
    cases={r["n_hex"]:r for r in records(args.manifest)}
    assert Counter((int(r["seed"]),r["panel"],int(r["bits"])) for r in cases.values())=={
        (s,p,b):1 for s in SEEDS for p in PANELS for b in range(72,105)}
    obs={}
    for r in records(args.timing):
        hex_n,m=r["n_hex"],int(r["method"])
        case=cases[hex_n]
        assert all(r[k]==case[k] for k in ("seed","id","bits","panel"))
        p,q,n=(int(case[k],16) for k in ("p_hex","q_hex","n_hex"))
        assert p<q and p*q==n and n.bit_length()==int(r["bits"])
        at=p+q-1-isqrt(4*n-1)
        assert at==int(case["target_offset"])
        assert (hex_n,m) not in obs and 0<=m<len(NAMES)
        cap=0 if m<4 else 65536 if m in (4,5) else 16777216
        hit=at<cap
        d,k,offset=int(r["divisor_hex"],16),int(r["hit_k"]),int(r["offset"])
        assert (d in (p,q) and k==1 and offset==at) if hit else (d==k==0 and offset==2**32-1), (hex_n,m)
        second=int(r["second"])
        assert second==int(m>=10 and at>=65536)
        v=[list(map(int,r[f].split(","))) for f in ("wall_ns","cpu_ns")]
        assert all(len(a)==4 and min(a)>0 for a in v)
        counts=tuple(int(r[k]) for k in ("survivors","roots","blocks"))
        obs[hex_n,m]=(median(v[0])/1000,median(v[1])/1000,hit,second,*counts)
    assert len(obs)==198*13
    for n in cases:
        assert obs[n,9][5]<=obs[n,8][5] and obs[n,12][5]<=obs[n,11][5]
        for long in (7,8,9):
            prefix=obs[n,5]
            both=obs[n,long+3]
            tail=obs[n,long]
            assert both[4:]==tuple(a+b*both[3] for a,b in zip(prefix[4:],tail[4:]))
    groups=[("all",list(cases))]
    for s in SEEDS:
        groups.append((f"all-{s}",[n for n,r in cases.items() if int(r["seed"])==s]))
    for p in PANELS:
        ns=[n for n,r in cases.items() if r["panel"]==p]
        groups.append((p,ns))
        groups.extend((f"{p}-{s}",[n for n in ns if int(cases[n]["seed"])==s]) for s in SEEDS)
    print("# Complete wall/CPU in µs, equal-weight means of input medians; 1782 bounded decisions + 594 phase transitions checked.")
    print("group","policy","inputs","stage_hits","second","wall_us","cpu_us","direct_over_method","survivors","roots","blocks",sep="\t")
    for group,ns in groups:
        av=[mean(obs[n,m][0] for n in ns) for m in range(len(NAMES))]
        for m,name in enumerate(NAMES):
            rows=[obs[n,m] for n in ns]
            print(group,name,len(ns),sum(a[2] for a in rows),sum(a[3] for a in rows),
                  f"{av[m]:.3f}",f"{mean(a[1] for a in rows):.3f}",f"{av[0]/av[m]:.4f}",
                  *(sum(a[j] for a in rows) for j in range(4,7)),sep="\t")
        for ref,cand in PAIRS:
            lo,hi=ratio_interval([obs[n,ref][0] for n in ns],[obs[n,cand][0] for n in ns])
            print("# paired",group,NAMES[ref],NAMES[cand],f"{av[ref]/av[cand]:.4f}",f"{lo:.4f}",f"{hi:.4f}",sep="\t")

if __name__=="__main__":
    main()
