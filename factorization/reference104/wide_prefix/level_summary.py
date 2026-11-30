"""Summarize the independent confirmation of the frozen whole-level schedule."""
import argparse
from collections import Counter
from pathlib import Path

from analyze import (GROUPS, ORACLE, aggregate, cell_draws, collect, compare_width_choice,
                     comparison, resources, scope_rows, width_choice, write)

HERE = Path(__file__).resolve().parent
CONTROLS = ("natural","full","none","general_tifa","signed_tifa","signed_main")
ARMS = {w:("trained",*CONTROLS) for w in (1,2)}


def compare_levels(base, keys, samples, count):
    values = aggregate(keys,samples)
    rows = []
    for r in CONTROLS:
        rows.append(comparison(base,"trained",[r],values,count,"direct_control"))
    for a in ("trained","natural","full"):
        other = [r for r in ARMS[base["workers"]] if r!=a]
        rows.append(comparison(base,a,other,values,count,"fastest_other_fixed_arm"))
    rows.append(compare_width_choice(base,"trained",values,count,
                                     "fastest_width_specific_control",width_choice(keys,samples,CONTROLS)))
    rows.append(comparison(base,ORACLE,ARMS[base["workers"]],values,count,
                           "best_strict_fixed_over_per_input_oracle"))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dir",type=Path,default=HERE)
    ap.add_argument("--out",type=Path)
    ap.add_argument("--bootstrap",type=int,default=1999)
    args = ap.parse_args()
    if args.bootstrap<40:
        ap.error("at least 40 bootstrap draws are required")
    dest = args.out or args.dir
    dest.mkdir(parents=True,exist_ok=True)
    panel,seen,med = collect(args.dir,ARMS,"level_confirmation_inputs.tsv","level_")
    summary,ratios = [],[]
    for w in ARMS:
        cells,samples = cell_draws(panel,med,w,args.bootstrap,ARMS)
        counts = Counter((s,b) for s,b,_ in cells)
        assert all(x==len(GROUPS) for x in counts.values()) and len({len(v) for v in cells.values()})==1
        a,b = scope_rows(cells,samples,panel,seen,med,w,ARMS,compare_levels)
        summary.extend(a)
        ratios.extend(b)
    write(dest/"level_summary.tsv",summary)
    write(dest/"level_ratios.tsv",ratios)
    write(dest/"level_resources.tsv",resources(args.dir,ARMS,"level_"))
    print(f"{len(panel)} inputs, {len(seen)} verified calls, {len(summary)} summary rows, {len(ratios)} ratios")


if __name__=="__main__":
    main()
