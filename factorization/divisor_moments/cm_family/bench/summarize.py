"""Validate the public evidence and summarize the frozen complete-factorization runs."""
import csv
import gzip
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

here = Path(__file__).resolve().parent
labels = {}
with (here / "../../octahedral/wide/labels.tsv").open() as source:
    for row in csv.DictReader(source, delimiter="\t"):
        n = int(row["n"])
        pair = tuple(int(row[k]) for k in ("p", "q"))
        assert pair[0] < pair[1] and math.prod(pair) == n
        assert all(all(p % d for d in range(2, math.isqrt(p) + 1)) for p in pair)
        labels[n] = (int(row["bits"]), pair)

arms = ["cm1", "cm4", "cm12", "general1", "general4", "general12", "edwards"]
runs = defaultdict(list)
with gzip.open(here / "timings.tsv.gz", "rt") as source:
    for row in csv.DictReader(source, delimiter="\t"):
        n = int(row["n"])
        arm = row["arm"]
        assert labels[n] == (int(row["bits"]), tuple(int(row[k]) for k in ("p", "q")))
        assert arm in arms and row["source"] in {"family", "edwards", "flint"}
        assert 0 < int(row["extract_ns"]) <= int(row["complete_ns"])
        runs[n, arm].append(row)

all_inputs = sorted(labels)
assert len(all_inputs) == 144
for n in all_inputs:
    for arm in arms:
        group = runs[n, arm]
        assert sorted(int(row["pass"]) for row in group) == [0, 1, 2, 3]
        assert len({(row["source"],row["stage"],row["attempts"]) for row in group}) == 1
    for pass_id in range(4):
        assert sorted(int(runs[n, arm][pass_id]["slot"]) for arm in arms) == list(range(7))
    for family in ("cm", "general"):
        success_at = None
        for cap in (1, 4, 12):
            row = runs[n, family + str(cap)][0]
            attempts = int(row["attempts"])
            assert 1 <= attempts <= cap
            if success_at is not None:
                assert row["source"] == "family" and attempts == success_at
            elif row["source"] == "family":
                success_at = attempts
            else:
                assert attempts == cap

def cost(n, arm, field):
    return median(int(row[field]) for row in runs[n, arm])

print("bits\tarm\tinputs\tfamily_hits\tstage_hits\tattempts_mean\textract_us\tcomplete_us\tfree_hits_ceiling\tpass_extraction_ratios_vs_edwards")
for width in ("all",48,56,60):
    ns = [n for n in all_inputs if width == "all" or labels[n][0] == width]
    for arm in arms:
        first = {n:runs[n,arm][0] for n in ns}
        hit = {n for n in ns if first[n]["source"] == "family"}
        stages = Counter(first[n]["stage"] for n in hit)
        attempts = mean(int(r["attempts"]) for r in first.values())
        extract = mean(cost(n,arm,"extract_ns") for n in ns)/1000
        total = mean(cost(n,arm,"complete_ns") for n in ns)/1000
        base = sum(cost(n,"edwards","extract_ns") for n in ns)
        charged = sum(cost(n,"edwards","extract_ns") for n in ns if n not in hit)
        ratios = [sum(int(runs[n,arm][k]["extract_ns"]) for n in ns)/
                  sum(int(runs[n,"edwards"][k]["extract_ns"]) for n in ns) for k in range(4)]
        print(width,arm,len(ns),len(hit),",".join(f"{s}={c}" for s,c in sorted(stages.items())) or "-",
              f"{attempts:.3f}",f"{extract:.3f}",f"{total:.3f}",f"{base/charged:.4f}",
              ",".join(f"{r:.3f}" for r in ratios),sep="\t")
print("\narm\tfirst_success_index_counts")
for arm in ("cm12","general12"):
    distribution = Counter(int(runs[n,arm][0]["attempts"]) for n in all_inputs
                           if runs[n,arm][0]["source"]=="family")
    print(arm,"\t",",".join(f"{k}={distribution[k]}" for k in range(1,13)),sep="")
print("\ncap\tcm_only\tboth\tgeneral_only\tneither")
for cap in (1,4,12):
    counts = Counter(tuple(runs[n,f+str(cap)][0]["source"]=="family" for f in ("cm","general"))
                     for n in all_inputs)
    print(cap,*(counts[k] for k in ((True,False),(True,True),(False,True),(False,False))),sep="\t")

print("\nwidth\tcm_budget\tgeneral_budget\tfixed_union_hits\tfree_hits_ceiling")
for width in ("all", 48, 56, 60):
    ns = [n for n in all_inputs if width == "all" or labels[n][0] == width]
    base = sum(cost(n, "edwards", "extract_ns") for n in ns)
    for cm, generic in [(i, 12-i) for i in range(13)] + [(12,12)]:
        hit = set()
        for n in ns:
            for family,cap in (("cm",cm),("general",generic)):
                entry = runs[n,family+"12"][0]
                if entry["source"]=="family" and int(entry["attempts"]) <= cap:
                    hit.add(n)
        charged = sum(cost(n,"edwards","extract_ns") for n in ns if n not in hit)
        print(width,cm,generic,len(hit),f"{base/charged:.4f}",sep="\t")
