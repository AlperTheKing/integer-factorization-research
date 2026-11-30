"""Describe the direct-call counterfactual with embedded msiqs above the existing cutoff."""
import argparse
from collections import defaultdict
import csv
import gzip
import random
import statistics
from pathlib import Path

from sieve_switch import WIDTHS, write

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("calls",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    values=defaultdict(list)
    with gzip.open(args.calls,"rt") as f:
        for row in csv.DictReader(f,delimiter="\t"):
            if row["arm"] in ("sieve","embedded"):
                values[int(row["bits"]),row["n_hex"],row["arm"]].append(int(row["wall_ns"])/1000)
    assert len(values)==128 and all(len(v)==4 for v in values.values())
    med={k:statistics.median(v) for k,v in values.items()}
    rows=[]
    for label,widths in [("low",[w for w in WIDTHS if w<156]),("high",[w for w in WIDTHS if w>=156]),("all",WIDTHS)]:
        groups=[]
        for w in widths:
            selected="sieve" if w<156 else "embedded"
            group=[(v,med[w,n,selected]) for (b,n,arm),v in med.items() if b==w and arm=="embedded"]
            assert len(group)==8
            groups.append(group)
        pairs=sum(groups,[])
        direct,replay=map(statistics.mean,zip(*pairs))
        rng=random.Random(815459);boot=[]
        for _ in range(4000):
            sample=[v for g in groups for v in rng.choices(g,k=len(g))]
            x,y=map(sum,zip(*sample));boot.append(x/y)
        boot.sort()
        rows.append(dict(bits=label,n=len(pairs),direct_embedded_us=round(direct,3),assembled_us=round(replay,3),
                         direct_over_assembled=direct/replay,low95=boot[100],high95=boot[3899]))
    write(args.output,rows)

if __name__=="__main__":main()
