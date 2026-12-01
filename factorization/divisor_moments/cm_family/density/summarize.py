"""Audit every timed pair against the withheld labels and summarize per-input medians."""
from collections import Counter, defaultdict
import csv
import gzip
from pathlib import Path
from statistics import mean, median

here = Path(__file__).resolve().parent

def table(path):
    with path.open() as source:
        return list(csv.DictReader(source, delimiter="\t"))

old = {int(row["n"]) for row in table(here / "../../octahedral/wide/inputs.tsv")}
labels = {int(r["n"]): (int(r["p"]), int(r["q"])) for r in table(here / "labels.tsv")}
assert len(labels) == 144 and not old.intersection(labels)
with gzip.open(here / "timings.tsv.gz", "rt") as stream:
    raw = list(csv.DictReader(stream, delimiter="\t"))

def classes(p):
    g = 6 if p % 3 == 1 else 2
    return len({pow(1593*(2**i), (p-1)//g, p) for i in range(6)})

methods = ["catalog","random","parameter","edwards"]
runs = defaultdict(list)
for row in raw:
    n = int(row["n"])
    assert (int(row["p"]),int(row["q"])) == labels[n]
    assert n == int(row["p"])*int(row["q"]) and n.bit_length() == int(row["bits"])
    runs[n,row["arm"]].append(row)
assert len(runs) == 144*len(methods)
for group in runs.values():
    assert {int(row["pass"]) for row in group} == set(range(4)) and len(group) == 4
    assert {int(row["slot"]) for row in group} == set(range(4))
    assert len({(r["source"],r["attempts"],r["stage"]) for r in group}) == 1
print("group\tinputs\tarm\tdirect_hits\tavg_attempts\textraction_us\tcomplete_us")
full = {n:sum(classes(p)==6 for p in pair) for n,pair in labels.items()}
for group,ns in [("all",list(labels))] + [(str(w),[n for n in labels if n.bit_length()==w]) for w in [48,56,60]] + [(f"full_{f}",[n for n in labels if full[n]==f]) for f in range(3)]:
    for arm in methods:
        entries = [runs[n,arm] for n in ns]
        def metric(k):
            return mean(median(int(row[k]) for row in rr) for rr in entries)/1000
        print(f"{group}\t{len(ns)}\t{arm}\t{sum(rr[0]['source']=='family' for rr in entries)}\t"
              f"{mean(int(rr[0]['attempts']) for rr in entries):.4f}\t{metric('extract_ns'):.3f}\t{metric('complete_ns'):.3f}")
print("split residue-class counts",sorted(Counter(classes(p) for pair in labels.values() for p in pair if p%3==1).items()))
print("inert residue-class counts",sorted(Counter(classes(p) for pair in labels.values() for p in pair if p%3==2).items()))
for arm in methods[:3]:
    med = {n:median(int(r["extract_ns"]) for r in runs[n,"edwards"]) for n in labels}
    hits = {n for n in labels if runs[n,arm][0]["source"]=="family"}
    print(arm,"free-hit extraction ceiling",round(sum(med.values())/sum(x for n,x in med.items() if n not in hits),4))
print("catalog/random differing hits",Counter((runs[n,"catalog"][0]["source"]=="family",runs[n,"random"][0]["source"]=="family") for n in labels))
