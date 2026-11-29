"""Aggregate complete deferred-window position and visit counts, by seed and width."""
import argparse
import csv
from pathlib import Path
from oracle_report import rows

def run(records,out):
    by={ (r["n_hex"],r["shape"],r["batch"]):r for r in records}
    full={r["n_hex"]:r for r in records if r["shape"]=="full"}
    if len(by)!=len(records) or len(records)!=132*9 or len(full)!=132: raise ValueError("invalid panel")
    w=csv.writer(out,delimiter="\t",lineterminator="\n")
    w.writerow("group shape batch cases splits positions visits distinct_polys full_over_positions left_over_positions full_over_visits".split())
    for group in ("all","105211","105223","72-79","80-87","88-96","97-104"):
        ns=[hx for hx,r in full.items() if group=="all" or group==r["seed"] or
            ("-" in group and int(group[:2])<=int(r["bits"])<=int(group.split("-")[1]))]
        def total(shape,g,key): return sum(int(by[n,shape,g][key]) for n in ns)
        for shape,g in dict.fromkeys((r["shape"],r["batch"]) for r in records):
            pos=total(shape,g,"checked_positions")
            vs=total(shape,g,"checked_segments")
            for n in ns:
                r=by[n,shape,g]
                if int(r["factor_hex"],16)*int(r["cofactor_hex"],16)!=int(n,16): raise ValueError("incorrect product")
            w.writerow([group,shape,g,len(ns),len(ns),pos,vs,total(shape,g,"distinct_polys"),
                        f"{total('full','1','checked_positions')/pos:.6f}",f"{total('left',g,'checked_positions')/pos:.6f}",
                        f"{total('full','1','checked_segments')/vs:.6f}"])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("results",type=Path); ap.add_argument("out",type=Path)
    a=ap.parse_args()
    with a.out.open("w") as out: run(rows(a.results),out)
