"""Summarize per-input prefix medians and paired bootstrap timing ratios."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import random
from statistics import fmean, median


def report(path, output):
    data = defaultdict(dict)
    with path.open() as src:
        for r in csv.DictReader(src,delimiter="\t"):
            k = int(r["seed"]),int(r["id"]),int(r["bits"])
            m = r["method"]
            if m in data[k]:
                raise ValueError("duplicate observation")
            ts = [[int(x) for x in r[f].split(",")] for f in ("wall_ns","cpu_ns")]
            if any(len(v) != 6 or min(v)<=0 for v in ts):
                raise ValueError("incomplete timing")
            data[k][m] = tuple(median(v)/1000 for v in ts)
    modes = ("classical","setup","polynomials","paint")
    if len(data) != 132 or any(set(group) != set(modes) for group in data.values()):
        raise ValueError("incomplete cohort")
    keys = sorted(data)
    groups = {"all":keys}
    for seed in sorted({k[0] for k in keys}):
        groups[str(seed)] = [k for k in keys if k[0]==seed]
    for low,high in ((72,80),(81,88),(89,96),(97,104)):
        groups[f"{low}-{high}"] = [k for k in keys if low<=k[2]<=high]
    with output.open("w") as dest:
        w = csv.writer(dest,delimiter="\t",lineterminator="\n")
        w.writerow(["group","method","n","wall_us","cpu_us","reference_over_method","lo95","hi95","reference_time_pct"])
        for group,ks in groups.items():
            n = len(ks)
            ref = [data[k]["classical"][0] for k in ks]
            for m in modes:
                vals = [data[k][m][0] for k in ks]
                cpu = fmean(data[k][m][1] for k in ks)
                rng = random.Random(105239)
                draws = []
                for _ in range(4000):
                    s = rng.choices(range(n),k=n)
                    draws.append(sum(ref[j] for j in s)/sum(vals[j] for j in s))
                draws.sort()
                ratio = sum(ref)/sum(vals)
                w.writerow([group,m,n,f"{fmean(vals):.3f}",f"{cpu:.3f}",f"{ratio:.4f}",
                            f"{draws[99]:.4f}",f"{draws[3899]:.4f}",f"{100/ratio:.3f}"])


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("raw",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    report(args.raw,args.output)
