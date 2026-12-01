"""Recompute the paired summary from the released single-call timings."""
from collections import defaultdict
import csv
import gzip
from pathlib import Path
from statistics import median
import sys

folder = Path(__file__).resolve().parent
times = defaultdict(dict)
with gzip.open(folder / "timings.tsv.gz", "rt") as file:
    for row in csv.DictReader(file, delimiter="\t"):
        key = (int(row["bits"]), int(row["n"]), int(row["residue"]))
        method = row["method"]
        run = int(row["pass"])
        assert run not in times[key, method]
        times[key, method][run] = int(row["ns"])
inputs = sorted({key for key, method in times})
assert len(inputs) == 320
assert all(set(v) == set(range(8)) for v in times.values())
assert all((key, method) in times for key in inputs for method in ("norm", "flint"))
out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
out.writerow(["group", "inputs", "positive", "norm_us", "flint_us", "norm_over_flint", "pass_ratios"])
for size in [0, 20, 24, 28, 32, 36]:
    for residue in [None, 0, 1]:
        selected = [key for key in inputs if (not size or key[0] == size) and (residue is None or key[2] == residue)]
        metrics = [sum(median(times[key, method].values()) for key in selected) / len(selected) / 1000
                   for method in ("norm", "flint")]
        ratios = []
        for run in range(8):
            a, b = (sum(times[key, method][run] for key in selected) for method in ("norm", "flint"))
            ratios.append(f"{a / b:.3f}")
        band = str(size) if size else "all"
        group = band + ({None: "", 0: "-inert", 1: "-split"}[residue])
        out.writerow([group, len(selected), sum(key[2] for key in selected), *(f"{x:.4f}" for x in metrics),
                      f"{metrics[0]/metrics[1]:.3f}", ",".join(ratios)])
