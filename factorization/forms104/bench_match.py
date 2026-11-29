"""Summarize a paired three-method crossover, stratified by preceding method."""
import argparse
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean, median

from bench_probe import records
from bench_inputs import SEEDS


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("samples",type=Path)
    ap.add_argument("manifest",type=Path)
    args=ap.parse_args()
    inputs={int(r["n_hex"],16):(int(r["seed"]),int(r["id"]),int(r["bits"])) for r in records(args.manifest)}
    samples={}
    metadata={}
    for r in records(args.samples):
        n=int(r["n_hex"],16)
        index=(int(r["seed"]),int(r["id"]),int(r["bits"]))
        before,method=int(r["preceding"]),int(r["method"])
        record=(int(r["k"]),int(r["qs_status"]))
        if inputs.get(n)!=index or not(0<=before<3 and 0<=method<3) or metadata.setdefault(n,record)!=record or not record[0]:
            raise ValueError("invalid input, branch or matching kernel metadata")
        key=(n,before,method)
        if key in samples:
            raise ValueError("duplicate sample row")
        entry=[]
        for clock in ("wall_ns","cpu_ns"):
            vals=list(map(int,r[clock].split(",")))
            if len(vals)!=6 or min(vals)<=0:
                raise ValueError("invalid six-sample timings")
            entry.append(median(vals)/1000)
        samples[key]=entry
    if len(inputs)!=192 or set(samples)!={(n,p,m) for n in inputs for p in range(3) for m in range(3)}:
        raise ValueError("incomplete crossover")
    print("# Methods: 0=classical direct MPQS, 1=same forms entry with stage disabled, 2=same entry with B32 depth6.")
    print("# 95% percentile intervals resample paired inputs within seed; 2000 draws. All durations are us/input.")
    print("cohort","clock","preceding","inputs","direct","disabled","depth6","extra_vs_disabled","extra_low",
          "extra_high","disabled/depth6",sep="\t")
    for cohort,seeds in [(1,SEEDS[:3]),(2,SEEDS[3:]),("combined",SEEDS)]:
        ids=[n for n,(seed,_,_) in inputs.items() if seed in seeds]
        for clock in (0,1):
            for before in (0,1,2,"all"):
                groups=range(3) if before=="all" else (before,)
                times={n:[mean(samples[n,p,m][clock] for p in groups) for m in range(3)] for n in ids}
                avg=[mean(times[n][m] for n in ids) for m in range(3)]
                by_seed=defaultdict(list)
                for n in ids:
                    by_seed[inputs[n][0]].append(times[n][2]-times[n][1])
                rng=Random(743102)
                diffs=sorted(sum(sum(rng.choices(vals,k=len(vals))) for vals in by_seed.values())/len(ids) for _ in range(2000))
                print(cohort,("wall","cpu")[clock],before,len(ids),*(f"{v:.3f}" for v in avg),
                      f"{avg[2]-avg[1]:.3f}",f"{diffs[49]:.3f}",f"{diffs[1949]:.3f}",f"{avg[1]/avg[2]:.4f}",sep="\t")


if __name__=="__main__":
    main()
