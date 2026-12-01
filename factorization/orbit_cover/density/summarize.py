import csv
from collections import defaultdict
import gzip
from pathlib import Path
from random import Random
from statistics import median, mean

root = Path(__file__).resolve().parent
seen = set()
arms = ("width", "density", "trained", "Edwards")
print("panel\tarm\tinputs\tfront_hits\tclasses\tcandidates\tsquare_tests\textract_us\tcomplete_us")
ratios = []
for panel in ("primary", "confirmation"):
    with (root / f"{panel}_labels.tsv").open() as f:
        labels = {int(x["n"]):(int(x["p"]),int(x["q"])) for x in csv.DictReader(f,delimiter="\t")}
    assert len(labels) == 256 and not seen.intersection(labels)
    seen.update(labels)
    groups = defaultdict(dict)
    with gzip.open(root/f"{panel}_times.tsv.gz", "rt") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            n, arm, rep = int(r["n"]), r["arm"], int(r["pass"])
            p,q=int(r["p"]),int(r["q"])
            assert labels[n] == (p,q) and p*q==n
            assert rep not in groups[n,arm] and arm in arms
            groups[n,arm][rep] = r
    assert len(groups)==256*4
    for g in groups.values():
        assert set(g)==set(range(4))
        assert len({tuple(r[k] for k in ("front","classes","candidates","squares")) for r in g.values()})==1
    costs={}
    for arm in arms:
        cases=[groups[n,arm] for n in labels]
        values=[mean(int(g[0][k]) for g in cases) for k in ("classes","candidates","squares")]
        times=[]
        for k in ("extract_ns","complete_ns"):
            costs[arm,k]=[median(int(r[k]) for r in g.values()) for g in cases]
            times.append(mean(costs[arm,k])/1000)
        print(panel,arm,len(cases),sum(int(g[0]["front"]) for g in cases),*(f"{v:.3f}" for v in values+times),sep="\t")
    for other in ("width","trained"):
        for key in ("extract_ns","complete_ns"):
            a,b=costs[other,key],costs["density",key]
            rng=Random(0x735c91)
            trials=[]
            for _ in range(4096):
                sample=rng.choices(range(len(a)),k=len(a))
                trials.append(sum(a[i] for i in sample)/sum(b[i] for i in sample))
            trials.sort()
            ratios.append([panel,other,"density",key,sum(a)/sum(b),trials[102],trials[3993]])
with (root/"paired.tsv").open("w") as f:
    print("panel","numerator","denominator","metric","time_ratio","lower95","upper95",sep="\t",file=f)
    for row in ratios:
        print(*row[:4],*(f"{v:.4f}" for v in row[4:]),sep="\t",file=f)
