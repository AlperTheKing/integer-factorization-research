"""Report endpoint times per input and resample the same labelled input pairs."""
import csv
import gzip
import random
import statistics
from pathlib import Path
from collections import defaultdict

HERE = Path(__file__).resolve().parent
with gzip.open(HERE/"time.tsv.gz", "rt") as f:
    rows = list(csv.DictReader(f,delimiter="\t"))
assert len(rows)==192
times = defaultdict(list)
fallbacks = defaultdict(int)
for r in rows:
    key = (r["split"],r["arm"],int(r["idx"]))
    times[key].append(int(r["complete_ns"])/1e6)
    fallbacks[key]+=int(r["fallback"])
assert all(len(t)==3 for t in times.values())
median = {key:statistics.median(value) for key, value in times.items()}
with (HERE/"summary.tsv").open("w") as output:
    w=csv.writer(output,delimiter="\t",lineterminator="\n")
    w.writerow("split arm inputs mean_input_median_ms median_input_median_ms lower_than_vo fallback_calls vo_over_arm ratio_lo_95 ratio_hi_95".split())
    for split,indices in (("archive",range(8)),("fresh",range(8,16))):
        for arm in ("vo","wide","dlp","msiqs"):
            x=[median[split,arm,i] for i in indices]
            y=[median[split,"vo",i] for i in indices]
            rng=random.Random(631699)
            ratios=[]
            for _ in range(10000):
                sample=rng.choices(range(len(x)),k=len(x))
                ratios.append(sum(y[j] for j in sample)/sum(x[j] for j in sample))
            ratios.sort()
            w.writerow((split,arm,len(x),round(statistics.mean(x),3),round(statistics.median(x),3),
                        sum(a<b for a,b in zip(x,y)),sum(fallbacks[split,arm,i] for i in indices),
                        round(sum(y)/sum(x),4),round(ratios[249],4),round(ratios[9749],4)))
