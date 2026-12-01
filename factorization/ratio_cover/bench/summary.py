import csv
import gzip
from math import isqrt
from pathlib import Path
from statistics import mean, median

here = Path(__file__).resolve().parent
panels = []
names = ["cover128", "cover512", "sequence128", "sequence512", "Hart480_128",
         "Hart480_512", "stride315_512", "Edwards", "FLINT"]

def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, "rt") as f:
        return list(csv.DictReader(f, delimiter="\t"))

for panel in ["primary", "confirmation"]:
    labels = {int(x["n"]): (int(x["p"]), int(x["q"])) for x in read(here/f"{panel}_labels.tsv")}
    assert len(labels) == 192
    for n, (p, q) in labels.items():
        assert p*q == n and p < q and p.bit_length() == q.bit_length()
        for f in (p, q):
            assert all(f%d for d in range(2, 1+isqrt(f)))
    rows = read(here/f"{panel}_timings.tsv.gz")
    assert len(rows) == 3*len(names)*len(labels)
    indexed = {}
    for row in rows:
        n = int(row["n"])
        assert tuple(int(row[k]) for k in ("p", "q")) == labels[n]
        assert n.bit_length() == int(row["bits"])
        assert int(row["inclusive_ns"]) >= int(row["extract_ns"])
        indexed.setdefault((n,row["arm"]),[]).append(row)
    for n in labels:
        for arm in names:
            group = indexed[n,arm]
            assert sorted(int(r["pass"]) for r in group) == [0,1,2]
            assert len({(r["entries"], r["source"]) for r in group}) == 1
        for turn in range(3):
            assert sorted(int(indexed[n,arm][turn]["slot"]) for arm in names) == list(range(len(names)))
    print(panel)
    print("bits\tarm\tsquare_hits\tinputs\tmean_entries\textract_us\tinclusive_us\tfree_hit_speed_ceiling")
    for bits in [40, 48, 56, 60, 0]:
        ns = [n for n in labels if not bits or n.bit_length() == bits]
        baseline = {n:median(int(r["extract_ns"]) for r in indexed[n,"Edwards"]) for n in ns}
        for arm in names:
            hits = {n for n in ns if indexed[n,arm][0]["source"] == "square"}
            def timing(key):
                return mean(median(int(r[key]) for r in indexed[n,arm]) for n in ns)/1000
            budget = mean(int(indexed[n,arm][0]["entries"]) for n in ns)
            ceiling = sum(baseline.values())/sum(v for n,v in baseline.items() if n not in hits)
            print(bits, arm, len(hits), len(ns), f"{budget:.2f}", f"{timing('extract_ns'):.3f}",
                  f"{timing('inclusive_ns'):.3f}", f"{ceiling:.4f}", sep="\t")
    panels.append(set(labels))
assert not (panels[0] & panels[1])
