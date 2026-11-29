"""Sensitivity calculation from measured prefix costs and exact earliest productive polynomial counts."""
import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean,median
from bench_report import records
from fusion import BUDGETS


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("fusion",type=Path)
    ap.add_argument("timings",type=Path)
    args=ap.parse_args()
    timings=defaultdict(dict)
    for r in records(args.timings):
        n=int(r["n_hex"],16)
        method=int(r["method"])
        key=(("stock","classical")[method],0) if method<2 else (
            "half" if method>=7 else "integer",int(r["steps"]))
        timings[n][key]=median(map(int,r["wall_ns"].split(",")))/1000
    assert len(timings)==198 and all(len(x)==12 for x in timings.values())
    base=min(mean(ts[k,0] for ts in timings.values()) for k in ("stock","classical"))
    live=defaultdict(dict)
    for r in records(args.fusion):
        n=int(r["n_hex"],16)
        family=r["family"]
        limit=int(r["cf_steps"])
        used=int(r["cf_steps_used"])
        # Credit earlier termination on a CF-only hit. Charge only the last fully crossed timed checkpoint.
        prev=max(t for t in BUDGETS if t<=used)
        paid=timings[n][family,prev] if prev else 0
        # Scale even one-time native costs by the cheaper remaining sieve-work fraction on this input.
        w=min(int(r["first_polynomial"])/int(r["native_polynomials"]),
              int(r["first_survivors"])/int(r["native_survivors"]))
        live[family,limit][n]=(paid,timings[n]["stock",0]*w)
    assert len(live)==12 and all(set(v)==set(timings) for v in live.values())
    print("family","cap","matched_best_us","crossed_prefix_us","scaled_native_us",
          "combined_model_us","best_ref/model",sep="\t")
    def emit(family,cap,values):
        cost=mean(a+b for a,b in values)
        print(family,cap,f"{base:.3f}",f"{mean(a for a,b in values):.3f}",f"{mean(b for a,b in values):.3f}",
              f"{cost:.3f}",f"{base/cost:.4f}",sep="\t")
    for (f,c),v in sorted(live.items()):
        emit(f,c,list(v.values()))
    best=[min((v[n] for v in live.values()),key=sum) for n in timings]
    emit("input-wise hindsight","all",best)


if __name__=="__main__":
    main()
