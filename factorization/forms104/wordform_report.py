"""Validate both clocks for all registered cases and summarize the 128-operation chains."""
import argparse
import csv
from pathlib import Path
from statistics import mean, median


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter="\t"))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest",type=Path)
    ap.add_argument("timings",type=Path)
    args=ap.parse_args()
    ids={r["n_hex"]:(r["seed"],r["id"],r["bits"]) for r in read(args.manifest)}
    rows={}
    methods=("FLINT","word-classical","word-short")
    for r in read(args.timings):
        n,method=r["n_hex"],r["method"]
        if ids[n]!=(r["seed"],r["id"],r["bits"]) or method not in methods or (n,method) in rows:
            raise ValueError("invalid timing record")
        times=[]
        for clock in ("wall_ns","cpu_ns"):
            samples=list(map(int,r[clock].split(",")))
            if len(samples)!=6 or min(samples)<=0:
                raise ValueError("invalid clock sample")
            times.append(median(samples)/1000)
        rows[n,method]=times
    if len(ids)!=192 or len(rows)!=3*len(ids):
        raise ValueError("incomplete cohorts")
    print("cohort\tinputs\tmethod\twall_us\tcpu_us\tFLINT_wall/method_wall")
    for name in ("primary","replication","all"):
        ns=[n for n,(s,_,_) in ids.items() if name=="all" or ((name=="primary")== (int(s)<=104711))]
        if len(ns)!=(192 if name=="all" else 96):
            raise ValueError("incorrect cohort size")
        ref=mean(rows[n,"FLINT"][0] for n in ns)
        for m in methods:
            wall,cpu=(mean(rows[n,m][clock] for n in ns) for clock in (0,1))
            print(name,len(ns),m,f"{wall:.3f}",f"{cpu:.3f}",f"{ref/wall:.4f}",sep="\t")


if __name__=="__main__":
    main()
