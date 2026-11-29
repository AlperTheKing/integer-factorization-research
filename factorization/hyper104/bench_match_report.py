"""Summarize the fully crossed, conditioned no-hit MPQS measurements."""
import argparse
from pathlib import Path
import random
from statistics import mean, median
from bench_report import records


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest",type=Path)
    ap.add_argument("timing",type=Path)
    args=ap.parse_args()
    inputs={r["n_hex"]:r for r in records(args.manifest) if r["panel"]=="ordinary"}
    obs={}
    multiplier={}
    for r in records(args.timing):
        n=r["n_hex"]
        assert all(r[k]==inputs[n][k] for k in ("seed","id","bits"))
        t=(n,int(r["prior"]),int(r["method"]))
        assert t not in obs and all(0<=v<3 for v in t[1:])
        assert multiplier.setdefault(n,r["k"])==r["k"] and int(r["k"])>0
        v=[list(map(int,r[f].split(","))) for f in ("wall_ns","cpu_ns")]
        assert all(len(a)==6 and min(a)>0 for a in v)
        obs[t]=[median(a)/1000 for a in v]
    assert len(inputs)==132 and len(obs)==9*132
    print("# Mean of the three predecessor-specific sample medians for each input, then averaged over inputs.")
    print("group","prior","method","n","wall_us","cpu_us","minus_disabled_us","delta_lo95","delta_hi95",sep="\t")
    for name,ns in [("all",list(inputs))]+[(seed,[n for n in inputs if inputs[n]["seed"]==seed])
                                            for seed in sorted({r["seed"] for r in inputs.values()})]:
        for prior in ((0,1,2),(0,),(1,),(2,)):
            for m,label in enumerate(("direct","disabled","enabled")):
                rows=[[mean(obs[n,j,m][i] for j in prior) for i in range(2)] for n in ns]
                ds=[row[0]-mean(obs[n,j,1][0] for j in prior) for row,n in zip(rows,ns)]
                rng=random.Random(104917)
                boot=sorted(sum(rng.choices(ds,k=len(ns)))/len(ns) for _ in range(1999))
                print(name,",".join(map(str,prior)),label,len(ns),f"{mean(a[0] for a in rows):.3f}",
                      f"{mean(a[1] for a in rows):.3f}",f"{mean(ds):.3f}",f"{boot[49]:.3f}",f"{boot[1949]:.3f}",sep="\t")

if __name__=="__main__":
    main()
