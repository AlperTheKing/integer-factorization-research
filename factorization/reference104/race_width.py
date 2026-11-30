"""Summarize same-input two-thread and four-thread controls on the 96-bit mixture."""
import argparse
from collections import defaultdict
import csv
import gzip
from pathlib import Path
import random
import statistics
import sys


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data",type=Path)
    a=parser.parse_args()
    with gzip.open(a.data,"rt") as f:
        raw=list(csv.DictReader(f,delimiter="\t"))
    groups=defaultdict(list)
    classes={}
    for r in raw:
        if int(r["bits"])==96:
            n=r["n_hex"]
            classes[n]=(r["panel"],r["shape"])
            groups[r["arm"],n].append(int(r["wall_ns"]))
    wall={k:statistics.median(v) for k,v in groups.items()}
    shapes=sorted({s for _,s in classes.values()})
    panels=sorted({p for p,_ in classes.values()})
    writer=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    writer.writerow(["subset","reference","N","race_us","reference_us","reference_div_race","lo95","hi95"])
    for cut in ("all",*panels,*shapes):
        ns=[n for n,k in classes.items() if cut=="all" or cut in k]
        strata=defaultdict(list)
        for n in ns: strata[classes[n]].append(n)
        rng=random.Random(851371)
        draws=[[n for g in strata.values() for n in rng.choices(g,k=len(g))] for _ in range(3000)]
        for ref in ("retained1","retained2","retained4","long2","sieve2","msiqs4","flint2"):
            def sums(seq):
                return sum(wall["race",n] for n in seq),sum(wall[ref,n] for n in seq)
            rt,base=sums(ns)
            ratios=sorted(b/t for t,b in map(sums,draws))
            writer.writerow([cut,ref,len(ns),f"{rt/len(ns)/1000:.3f}",f"{base/len(ns)/1000:.3f}",
                             f"{base/rt:.5f}",f"{ratios[74]:.5f}",f"{ratios[2924]:.5f}"])


if __name__=="__main__":
    main()
