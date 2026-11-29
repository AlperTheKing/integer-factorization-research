"""Aggregate the relation census separately for each fixed seed and together."""
import argparse
import csv
from pathlib import Path


def summarize(rows, out):
    writer=csv.writer(out,delimiter="\t",lineterminator="\n")
    writer.writerow("seed method inputs positions native_polys budget smooth partial first_factor_polys baseline_over_method wins ties losses".split())
    seeds=sorted({r["seed"] for r in rows})
    methods=list(dict.fromkeys(r["method"] for r in rows))
    for seed in ["both"]+seeds:
        selected=[r for r in rows if seed=="both" or r["seed"]==seed]
        refs={r["n_hex"]:int(r["first_factor_poly"]) for r in selected if r["method"]=="evaluated"}
        for m in methods:
            obs=[r for r in selected if r["method"]==m]
            first=[int(r["first_factor_poly"]) for r in obs]
            if len(obs)!=len(refs) or min(first)<=0:
                raise ValueError("incomplete panel")
            ref=[refs[r["n_hex"]] for r in obs]
            sums=[sum(int(r[c]) for r in obs) for c in ("positions","polys","budget","smooth","partial")]
            writer.writerow([seed,m,len(obs),*sums,sum(first),f"{sum(ref)/sum(first):.6f}",
                             sum(x>y for x,y in zip(ref,first)),sum(x==y for x,y in zip(ref,first)),
                             sum(x<y for x,y in zip(ref,first))])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ledger",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    with args.ledger.open() as data, args.output.open("w") as out:
        summarize(list(csv.DictReader(data,delimiter="\t")),out)
