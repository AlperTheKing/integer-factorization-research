"""Matched cofactor-quotient comparison on five narrow and five wider synthetic widths."""
import argparse
import csv
import gzip
from pathlib import Path
from unittest.mock import patch

import bench
import joint_holdout
import tune_study


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("joint","lift","grid","panel","prefix"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    if a.grid.name!="siqs.tuning" or bench.sha(a.grid)!=joint_holdout.GRID_SHA:
        raise ValueError("unexpected tuning table")
    pins={k:bench.sha(getattr(a,k)) for k in ("joint","lift","grid","panel")}
    with a.panel.open() as f:
        panel=list(csv.DictReader(f,delimiter="\t"))
    cases,runs=[],[]
    for group,widths in joint_holdout.GROUPS.items():
        rows=[r for r in panel if int(r["bits"]) in widths]
        if len(rows)!=40:
            raise ValueError("expected 40 inputs per range")
        table=a.grid if group.startswith("grid") else None
        for block in range(2):
            order=("lift","joint") if block else ("joint","lift")
            seq=rows[13:]+rows[:13] if block else rows
            arms={name:(getattr(a,name).resolve(),table) for name in order}
            cr,rr=tune_study.measure(seq,arms,group)
            cases.extend((g,rep+4*block,*rest) for g,rep,*rest in cr)
            runs.extend((g,rep+4*block,*rest) for g,rep,*rest in rr)
    if any(row[7] for row in cases) or len(cases)!=1280 or len(runs)!=32:
        raise ValueError("missing rows or fallback")
    if pins!={k:bench.sha(getattr(a,k)) for k in pins}:
        raise ValueError("an input changed during the run")
    def dest(suffix):
        return Path(str(a.prefix)+suffix)
    with gzip.open(dest("-cases.tsv.gz"),"xt") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group round slot engine seed id bits fallback wall_ns cpu_ns".split())
        w.writerows(cases)
    bench.write_table(dest("-runs.tsv"),"group round slot engine verified fallbacks process_ns",runs)
    with patch.object(joint_holdout,"COMPARISONS",(("joint","lift"),)):
        rows=list(joint_holdout.summaries(cases))
    bench.write_table(dest("-summary.tsv"),"group control candidate n A_us B_us A_div_B ci_low ci_high B_wins",rows)
    for row in rows:
        print(*row,sep="\t")
    print(pins)


if __name__=="__main__":
    main()
