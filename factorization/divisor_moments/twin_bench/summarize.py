"""Rebuild the fixed panel summary from the compressed per-call timings."""
import collections
import csv
import gzip
import sys
from pathlib import Path
from statistics import mean, median

root = Path(__file__).resolve().parent
with gzip.open(root / (sys.argv[1] if len(sys.argv)>1 else "timings.tsv.gz"), "rt") as source:
    rows = list(csv.DictReader(source, delimiter="\t"))

groups = collections.defaultdict(list)
for row in rows:
    groups[row["n"], row["method"]].append(row)
assert len(groups) == 128
for group in groups.values():
    assert sorted(int(r["pass"]) for r in group) == list(range(6))
    assert len({(r["p"], r["q"], r["stage"], r["four_square_probes"], r["slices"],
                r["projected_pairs"]) for r in group}) == 1

first = [r for r in rows if r["pass"] == "0" and r["method"] == "twin"]
print("inputs", len(first), "calls", len(rows))
print("stages", dict(collections.Counter(r["stage"] for r in first)))
for name in ["four_square_probes", "slices", "projected_pairs"]:
    values = [int(r[name]) for r in first]
    print(name, "total", sum(values), "median", median(values), "max", max(values))
for clock in ["extract_ns", "complete_ns"]:
    times = [mean(median(int(r[clock]) for r in group)
                  for (_, arm), group in groups.items() if arm == method)
             for method in ["twin", "flint"]]
    ratios = []
    for step in range(6):
        totals = [sum(int(r[clock]) for r in rows if r["method"] == arm
                      and int(r["pass"]) == step) for arm in ["twin", "flint"]]
        ratios.append(totals[0] / totals[1])
    print(clock, "twin", f"{times[0]:.4f}", "flint", f"{times[1]:.4f}",
          "ratio", f"{times[0]/times[1]:.4f}",
          "passes", ",".join(f"{v:.3f}" for v in ratios))
