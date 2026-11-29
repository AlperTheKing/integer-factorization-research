"""Summarize censored fixed-schedule opportunities and zero-cost-stage fallback bounds."""
import argparse
import csv
from pathlib import Path
from statistics import median
from collections import defaultdict


def rows(path):
    with path.open() as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")),delimiter="\t"))


def run(ledger,timings,out):
    groups=defaultdict(list)
    control={r["n_hex"]:median(map(int,r["wall_ns"].split(","))) for r in timings if r["method"]=="classical"}
    full={r["n_hex"]:r for r in ledger if r["rule"]=="full"}
    if set(control)!=set(full) or len(full)!=132: raise ValueError("incorrect panel")
    for r in ledger:
        for seed in ("both",r["seed"]):
            groups[seed,r["rule"],int(r["denominator"])].append(r)
    w=csv.writer(out,delimiter="\t",lineterminator="\n")
    w.writerow("seed rule denominator cases splits positions smooth partial density_vs_full charged_polys charged_positions hit_charged_positions failed_reference_us_per_input free_stage_ratio".split())
    for (seed,name,d),obs in groups.items():
        if len(obs)!=(132 if seed=="both" else 66): raise ValueError("incomplete group")
        def sumcol(key): return sum(int(r[key]) for r in obs)
        smooth,partial,positions=(sumcol(k) for k in ("smooth","partial","selected_positions"))
        refrows=[full[r["n_hex"]] for r in obs]
        base_yield=sum(int(r["smooth"])+int(r["partial"]) for r in refrows)/sum(int(r["full_positions"]) for r in refrows)
        hit=[r for r in obs if int(r["first_factor_poly"])]
        miss_cost=sum(control[r["n_hex"]] for r in obs if not int(r["first_factor_poly"]))
        complete=sum(control[r["n_hex"]] for r in obs)
        w.writerow([seed,name,d,len(obs),len(hit),positions,smooth,partial,f"{(smooth+partial)/positions/base_yield:.5f}",
                    sumcol("charged_polys"),sumcol("charged_positions"),sum(int(r["charged_positions"]) for r in hit),
                    f"{miss_cost/len(obs)/1000:.5f}",
                    f"{complete/miss_cost:.5f}" if miss_cost else "inf"])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("ledger","timings","output"):
        ap.add_argument(name,type=Path)
    args=ap.parse_args()
    with args.output.open("w") as out:
        run(rows(args.ledger),rows(args.timings),out)
