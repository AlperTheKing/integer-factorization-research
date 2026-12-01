"""Conditional two-stage targets from earlier, same-input complete endpoint medians."""
from collections import defaultdict
import csv
import gzip
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
with gzip.open(HERE.parents[1]/"family_order/bench/calls.tsv.gz","rt") as source:
    medians = defaultdict(list)
    for row in csv.DictReader(source,delimiter="\t"):
        if row["group"] == "balanced":
            key = row["seed"],row["index"],row["arm"],int(row["workers"])
            medians[key].append(int(row["wall_ns"]))
assert all(len(group)==3 for group in medians.values())
data = {key:median(values) for key,values in medians.items()}
ids = sorted({(k[0],k[1]) for k in data})
assert len(ids)==12
rows=[]
for arm in ("vo_stock","vo_q8","vo_q9_native"):
    x=[data[seed,idx,arm,1] for seed,idx in ids]
    t=[data[seed,idx,"root_cache",2] for seed,idx in ids]
    for (seed,idx),a,b in zip([*ids,("sum","sum")],[*x,sum(x)],[*t,sum(t)]):
        rows.append(dict(vo_arm=arm,seed=seed,idx=idx,vo_1_ns=a,cached_2_ns=b,
                         min_stage_needed_ns=a-b,min_stage_fraction=round((a-b)/a,9),
                         max_serial_ns=2*b-a,ideal_half_fits=int(a<=2*b)))
with (HERE/"targets.tsv").open("w") as dest:
    writer=csv.DictWriter(dest,rows[0].keys(),delimiter="\t",lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
