"""Post-hoc best-of-two bound on the fixed timings; no factoring code uses labels."""
import csv
import gzip
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

samples = defaultdict(list)
with gzip.open(Path(__file__).with_name("timings.tsv.gz"), "rt") as source:
    for row in csv.DictReader(source, delimiter="\t"):
        samples[int(row["bits"]), int(row["n"]), row["arm"]].append(row)

print("bits inputs klein_wins_extract ecm_extract_us oracle_extract_us "
      "ecm_over_oracle effective_klein_ns_per_step parity_budget_ns_per_step")
for bits in sorted({b for b, n, arm in samples}):
    ns = sorted({n for b, n, arm in samples if b == bits})
    def extract(q, method):
        group = samples[bits, q, method]
        assert len(group) == 3
        return median(int(r["extract_ns"]) for r in group)
    a = [extract(n, "klein") for n in ns]
    b = [extract(n, "edwards") for n in ns]
    steps = []
    for n in ns:
        distinct = {int(r["steps"]) for r in samples[bits, n, "klein"]}
        assert len(distinct) == 1
        steps.append(distinct.pop())
    best = mean(min(x,y) for x,y in zip(a,b))
    print(bits, len(ns), sum(x<y for x,y in zip(a,b)),
          f"{mean(b)/1000:.3f} {best/1000:.3f} {mean(b)/best:.4f}",
          f"{mean(a)/mean(steps):.3f} {mean(b)/mean(steps):.3f}")
