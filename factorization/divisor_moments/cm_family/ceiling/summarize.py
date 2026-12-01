"""Expected endpoint hits and hypothetical cost ceilings on the fixed labeled panel."""
import csv
import gzip
import math
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

here = Path(__file__).resolve().parent
with (here / "probabilities.tsv").open() as source:
    panel = list(csv.DictReader(source, delimiter="\t"))
edwards = defaultdict(list)
with gzip.open(here / "../../cm_stage2/pilot/timings.tsv.gz", "rt") as source:
    for row in csv.DictReader(source, delimiter="\t"):
        if row["arm"] == "edwards":
            edwards[row["n"]].append(int(row["extract_ns"]))
assert len(edwards) == len(panel) == 144
assert all(len(v) == 4 for v in edwards.values())
policy_mode = sys.argv[1:] == ["--unlimited"]
if policy_mode:
    print("bits\tclass_selection\tmax_ns_for_2x\tmax_ns_for_10x\tmax_ns_for_20x\tspeed_ceiling_at_1000ns")
else:
    print("bits\tclass_selection\ttrials\tinputs\texpected_successes\tmedian_one_probe\tbelow_1e-4\tmean_probes_used\tbreak_even_ns_per_probe\tfree_probe_speed_ceiling")
for bits in ("48", "56", "60", "all"):
    rows = [r for r in panel if r["bits"] == bits or bits == "all"]
    times = [median(edwards[r["n"]]) for r in rows]
    for kind in ("uniform", "oracle"):
        prob = [float(r[f"{kind}_probability"]) for r in rows]
        if policy_mode:
            def speed(c):
                expected = sum(min(t, c / p) if p > 0 else t for t,p in zip(times,prob))
                return sum(times) / expected
            thresholds = []
            for target in (2, 10, 20):
                low, high = 0., max(times)
                for _ in range(96):
                    mid = (low + high) / 2
                    if speed(mid) >= target:
                        low = mid
                    else:
                        high = mid
                thresholds.append(low)
            print(bits, kind, *(f"{v:.6f}" for v in thresholds), f"{speed(1000):.6f}", sep="\t")
            continue
        for trials in (1, 4, 12):
            hits = [1. if p == 1. else -math.expm1(trials * math.log1p(-p)) for p in prob]
            uses = [h / p if p > 0 else trials for h, p in zip(hits, prob)]
            saved = sum(h * t for h, t in zip(hits, times))
            print(f"{bits}\t{kind}\t{trials}\t{len(rows)}\t{sum(hits):.6f}\t{median(prob):.9f}\t"
                  f"{sum(p < 1e-4 for p in prob)}\t{mean(uses):.6f}\t{saved / sum(uses):.3f}\t"
                  f"{sum(times)/(sum(times)-saved):.6f}")
